"""Oyun sonu veritabani islemleri GAMES_LOCK disinda yapilir: yavas veritabani diger
odalarin hamlelerini bekletmez. Sonuc (game_over) yine dogru ve tek kez gider.
Turnuva (arena) oyunlari icin ayni testler test_arena_games.py'de."""

import pytest

from conftest import P1_VERTICAL_WIN, login_token, play, spy_lock, start_match, wait_until


class TestFinishingWindow:
    """DB yazilirken (kilit disinda) oda 'finishing' durumundadir."""

    def test_rematch_refused_until_result_is_set(self, server, sio, no_database):
        room_id, a, b = start_match(sio)
        with server.GAMES_LOCK:
            room = server.GAMES[room_id]
            room['game'].game_over = True
            room['finishing'] = True
        a.emit('rematch_request', {'room_id': room_id})
        b.emit('rematch_request', {'room_id': room_id})
        assert a.wait_for('error')['code']
        with server.GAMES_LOCK:
            assert room['game_no'] == 1 and not room['rematch']

    def test_spectator_join_omits_missing_result(self, server, sio, no_database):
        room_id, a, b = start_match(sio)
        with server.GAMES_LOCK:
            room = server.GAMES[room_id]
            room['game'].game_over = True
            room['finishing'] = True
            room['result'] = None
        s = sio()
        s.emit('join_game', {'room_id': room_id, 'user_id': 'watcher'})
        view = s.wait_for('game_joined')
        assert view['role'] == 'spectator' and 'result' not in view


@pytest.mark.db
class TestRatedFinishOutsideLock:
    def test_rated_game_elo_and_record_without_lock(self, server, sio, http, database, monkeypatch):
        calls = []
        spy_lock(server, monkeypatch, ('update_elo_by_username', 'record_game'), calls)
        tokens = (login_token(http, 'alice'), login_token(http, 'bob'))
        room_id, a, b = start_match(sio, tokens=tokens)
        play(room_id, a, b, P1_VERTICAL_WIN)
        over = a.wait_for('game_over')
        assert over['elo_changes']['p1'] > 0 and over['new_ratings']['p1'] is not None
        assert a.wait_for('elo_update')['change'] == over['elo_changes']['p1']
        assert [n for n, _ in calls] == ['update_elo_by_username', 'record_game']
        assert all(not held for _, held in calls), calls
        assert len(database.get_user_games('alice')) == 1


class TestDeferredRobustness:
    def test_finishing_room_counts_as_live_for_tournament(self, server, sio, no_database):
        # Son oyunun puani yazilirken (finishing) turnuva bitmis sayilmaz
        room_id, a, b = start_match(sio)
        with server.GAMES_LOCK:
            room = server.GAMES[room_id]
            room['tournament_id'] = 77
            room['game'].game_over = True
            room['finishing'] = True
        assert server._arena_live_games(77) == 1
        with server.GAMES_LOCK:
            room['finishing'] = False
        assert server._arena_live_games(77) == 0

    def test_emit_failure_does_not_leave_room_finishing(self, server, sio, no_database, monkeypatch):
        room_id, a, b = start_match(sio)
        real_emit = server.socketio.emit

        def flaky(event, *args, **kwargs):
            if event == 'game_over':
                raise RuntimeError("yayin patladi")
            return real_emit(event, *args, **kwargs)
        monkeypatch.setattr(server.socketio, 'emit', flaky)
        play(room_id, a, b, P1_VERTICAL_WIN)
        with server.GAMES_LOCK:
            room = server.GAMES[room_id]
        assert wait_until(lambda: room['game'].game_over)
        assert not room.get('finishing') and room['result'] is not None

    def test_base_exception_in_job_does_not_leak_jobs(self, server):
        ran = []

        def bad():
            raise KeyboardInterrupt

        with pytest.raises(KeyboardInterrupt):
            with server.GAMES_LOCK:
                server.GAMES_LOCK.after_release(bad)
                server.GAMES_LOCK.after_release(lambda: ran.append(1))
        with server.GAMES_LOCK:
            pass
        assert ran == []   # kalan is sonraki, ilgisiz bir istekte calismaz


@pytest.mark.db
class TestRatingsReadFailure:
    def test_elo_kept_when_ratings_read_fails(self, server, sio, http, database, monkeypatch):
        tokens = (login_token(http, 'alice'), login_token(http, 'bob'))
        room_id, a, b = start_match(sio, tokens=tokens)

        def boom(uid):
            raise RuntimeError("okuma patladi")
        monkeypatch.setattr(server, 'get_user_info', boom)
        play(room_id, a, b, P1_VERTICAL_WIN)
        over = a.wait_for('game_over')
        assert over['elo_changes']['p1'] > 0        # yazilmis ELO degisimi kaybolmaz
        assert len(database.get_user_games('alice')) == 1
