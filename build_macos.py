"""Build a Finder launcher using the Mac's Python and FFmpeg."""
from pathlib import Path
import plistlib
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
CONTENTS = 'Frame.app/Contents/'
INFO = dict(CFBundleName='Frame', CFBundleExecutable='Frame',
            CFBundleIdentifier='local.frame.videostudio', CFBundlePackageType='APPL',
            CFBundleShortVersionString='1.0', CFBundleVersion='1',
            NSHighResolutionCapable=True, NSMoviesFolderUsageDescription='Lưu video vào Movies/Frame.')


def build():
    archive = ROOT/'Frame-macOS.zip'
    with ZipFile(archive, 'w', ZIP_DEFLATED) as bundle:
        bundle.writestr(CONTENTS+'Info.plist', plistlib.dumps(INFO))
        bundle.write(ROOT/'macos/Frame', CONTENTS+'MacOS/Frame')
        for name in ('studio.py', 'studio.html', 'make_videos.py', 'assets/outro.mp3',
                     'images/bg.png', 'images/end-facebook.png', 'images/end-instagram.png'):
            bundle.write(ROOT/name, CONTENTS+'Resources/'+name)
    print(archive)


if __name__ == '__main__':
    build()
