"""Build the desktop application as a standard Python zipapp."""
import zipapp
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree, copy2
base = Path(__file__).resolve().parent
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ('digimarket.py', 'data_io.py', 'data_validator.py'):
        copy2(base/'app'/name, root/name)
    copytree(base/'app'/'market', root/'market', ignore=lambda p,n: ['__pycache__'])
    (root/'__main__.py').write_text('''from pathlib import Path
import sys
import digimarket as d
d.DIR = str(Path(sys.argv[0]).resolve().parent / "data")
d.root = d.tk.Tk()
d.root.title("DigiMarket")
d.root.geometry("1100x680")
d.root.minsize(990, 560)
d.setup_style()
d.load()
d.login_screen()
d.root.mainloop()
''', encoding='utf8')
    zipapp.create_archive(root, base/'DigiMarket.pyz', compressed=True)
