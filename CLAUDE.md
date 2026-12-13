# CLAUDE.md — Connect Four Pro Ultimate

Bu dosya, bu depoda çalışan Claude Code oturumları içindir. Sahip: Eren (Türkçe yazar; ona Türkçe, kısa ve sonucu önce söyleyerek cevap ver).

## Proje
Bitirme projesinden gelen Connect Four: Unity 6 / C# WebGL istemcisi + Python Flask-SocketIO sunucusu + PostgreSQL (ELO, maç geçmişi, Arena turnuvası).
- Python sürümü ve AI: `src/` (`game_core.py`, `ai_vs_human.py`, `server.py`, `database.py`, `arena.py`, `config.py`)
- Unity istemcisi: `unity/Assets/Scripts/{Core,AI,Net,Game,UI}`; C# motoru Python motoruyla altın vektörlerle eşlenir (`scripts/export_ai_vectors.py`, `tests/csharp/vectors`)
- Kurulum ve yayın belgesi: `docs/KURULUM.md` (bölüm 13 Render, bölüm 14 itch.io)

## Komutlar
- Lint: `ruff check src tests benchmarks scripts`
- Python testleri: `pytest` (DB testleri `TEST_DATABASE_URL` ister; işaretler: `db`, `gui`, `slow`)
- C# testleri: önce sunucuyu başlat (`cd src && python server.py`, sonra `python scripts/wait_for_server.py`), ardından `dotnet test tests/csharp`
- Altın vektörler güncel mi: `python scripts/export_ai_vectors.py && git diff --exit-code tests/csharp/vectors`
- Yardımcı betik: `run.sh` / `run.bat` (`server`, `client`, `web`, `build-web`, `test`, `test-cs`)
- Windows'ta sanal ortam: `.venv/Scripts/python`

## CI ve yayın
- İş akışları: `tests.yml`, `unity-webgl.yml`, `docker-image.yml`, `itch-webgl.yml`, `arena-cheat-check.yml`
- Sunucu: Render web servisi `connect-four-pro` (Frankfurt, ücretsiz plan, imaj tabanlı): `ghcr.io/erenyildiz23/connectfourpro-ultimate:latest`. Adres: https://connect-four-pro.onrender.com
- Render yeni imajı kendiliğinden çekmez: ya `RENDER_DEPLOY_HOOK_URL` secret'ı tanımlı olmalı ya da Render panelinden Manual Deploy gerekir.
- itch.io: https://erenyildiz23.itch.io/connectfourpro-ultimate (HTML5). Zip `scripts/make_itch_zip.py` ile üretilir.

## Sahibin girdiği ayarlar (değerleri asla isteme, okuma, yazma, loglama)
| Ad | Nerede | Not |
|---|---|---|
| `ARENA_CHECK_SECRET` | Render env + GitHub Actions secret | Aynı uzun rastgele değer; hile kontrolü uç noktasını korur |
| `CONNECT4_PUBLIC_SERVER_URL` | GitHub Actions *variable* | `https://connect-four-pro.onrender.com`, sonda `/` yok; arena-cheat-check ve itch-webgl bunsuz atlanır |

## Durum (14 Ara 2026)
- PR #10 (Arena turnuvası) 20 Kas'ta main'e birleşti (`ae574cc`). Render'daki canlı sürüm 18 Kas'tan; Arena henüz canlıda değil.
- Eren yukarıdaki iki ayarı girdiğini söyleyene kadar yayınla ilgili adımlar bekler.
- `arena-cheat-check` her gün 03:30 UTC'de (06:30 TR) planlı ve deneme modunda değil. Ayarlar girildikten sonra ilk iş: Actions'ta `dry_run` işaretli elle bir çalıştırma ve çıktısının Eren'e özetlenmesi.

## Sıradaki işler (ayar beklemeden yapılabilir)
Her biri için ayrı dal, testler yeşil, PR aç; birleştirmeden önce Eren'e sor.
1. `ARENA_CHECK_SECRET` ve `CONNECT4_PUBLIC_SERVER_URL`'ü `render.yaml` ve `docs/KURULUM.md` içinde belgele (değer yazmadan).
2. `games.tournament_id` sütununa indeks ekle (geriye uyumlu migration).
3. Arena oyunu bitince ELO, oyun kaydı ve turnuva puanını tek bir veritabanı işleminde yaz.
4. Aynı oyuncunun iki sekmeden ikinci bir turnuva açabilmesini engelle (test ile).
5. `_finish_game` / `_abort_game` içinde `GAMES_LOCK` altında yapılan veritabanı işlemlerini kilidin dışına taşı.
6. Tasarım ve plan belgelerinde turnuva adındaki eski "'nın" ekini düzelt.

## Kurallar
- `main`'e doğrudan push yok; dal + PR. Birleştirme, Render yayını, itch.io yüklemesi ve devlog için Eren'in açık onayı gerekir.
- Testi atlama, devre dışı bırakma veya karantinaya alma yok.
- Kurulu PostgreSQL'e ve gerçek verilere dokunma; testlerde geçici veritabanı kullan.
- Hile kontrolünü gerçek modda ilk kez çalıştırmadan önce mutlaka `dry_run` ile dene; herkese açık işaretleme geri alınması zor bir adımdır.
