"""Build a native AppleScript launcher with the system tools on macOS."""
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
FILES = ('studio.py', 'studio.html', 'make_videos.py', 'assets/outro.mp3',
         'images/bg.png', 'images/end-facebook.png', 'images/end-instagram.png')


def package(app):
    contents = app/'Contents'
    resources = contents/'Resources'
    for name in FILES:
        target = resources/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, target)
    shutil.copyfile(ROOT/'macos/Frame', resources/'Frame')
    plist = contents/'Info.plist'
    info = plistlib.loads(plist.read_bytes())
    info.update(CFBundleName='Frame', CFBundleIdentifier='local.frame.videostudio',
                CFBundleShortVersionString='1.1', CFBundleVersion='2',
                NSMoviesFolderUsageDescription='Lưu video vào Movies/Frame.')
    plist.write_bytes(plistlib.dumps(info))


def build():
    if sys.platform != 'darwin':
        raise SystemExit('Hãy chạy python3 build_macos.py trên macOS để tạo Frame.app.')
    archive = ROOT/'Frame-macOS.zip'
    with TemporaryDirectory(dir=ROOT) as tmp:
        app = Path(tmp)/'Frame.app'
        subprocess.run(['/usr/bin/osacompile', '-o', app, ROOT/'macos/Frame.applescript'], check=True)
        package(app)
        subprocess.run(['/usr/bin/codesign', '--force', '--sign', '-', app], check=True)
        subprocess.run(['/usr/bin/codesign', '--verify', '--strict', app], check=True)
        result = Path(tmp)/archive.name
        subprocess.run(['/usr/bin/ditto', '-c', '-k', '--keepParent', app, result], check=True)
        result.replace(archive)
    print(archive)


if __name__ == '__main__':
    build()
