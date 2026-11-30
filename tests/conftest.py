"""pytest ortak ayarları: kg paketini içe aktarılabilir yapar, örnek dosyaları şimdiki zamana göre üretir."""
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.path.insert(0, str(KOK / "tests"))

import fixtures_uret  # noqa: E402
from kg import ortak  # noqa: E402

# Örnek dosyalar her test çalışmasında şimdiki zamana göre yeniden üretilir (testler zamanla eskimesin).
ortak.FIXTURE = fixtures_uret.uret(Path(tempfile.mkdtemp()) / "ornek")
