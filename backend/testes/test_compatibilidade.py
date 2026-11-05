"""O PRISMA roda em Python 3.10 ou mais novo (README). Este teste pega sintaxe que só existe no 3.12+
(aspas iguais ou barra invertida dentro de f-string), que quebrou o renderizador em computadores com Python antigo."""
import shutil
import subprocess
import unittest
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1]


class TestPythonAntigo(unittest.TestCase):
    def test_compila_com_python_mais_antigo_disponivel(self):
        antigo = next((p for p in ("python3.10", "python3.11") if shutil.which(p)), None)
        if not antigo:
            self.skipTest("sem Python 3.10 ou 3.11 nesta máquina")
        arquivos = [str(p) for p in (PASTA / "adaptador").glob("*.py")] + [str(PASTA.parent / "app.py")]
        r = subprocess.run([antigo, "-m", "py_compile", *arquivos], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
