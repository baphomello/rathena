"""Install the x86 Win32::Console module into this lab's isolated runtime."""
import hashlib
import os
from pathlib import Path
import subprocess
import tarfile
import urllib.request

import config

URL = 'https://cpan.metacpan.org/authors/id/J/JD/JDB/Win32-Console-0.10.tar.gz'
SHA256 = 'd3a0d5a88539823a4817e80869593c13ad8a5f487697ae419c7c79af965b9263'


def ensure():
    base = config.RUNTIME / 'dependencies'
    install = base / 'perl5'
    arch = install / 'lib' / 'perl5' / 'MSWin32-x86-multi-thread'
    if (arch / 'Win32' / 'Console.pm').is_file() and (arch / 'auto' / 'Win32' / 'Console' / 'Console.dll').is_file():
        return
    base.mkdir(parents=True, exist_ok=True)
    archive = base / 'Win32-Console-0.10.tar.gz'
    if not archive.exists():
        urllib.request.urlretrieve(URL, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError('The Win32::Console archive checksum does not match.')
    with tarfile.open(archive) as source:
        source.extractall(base, filter='data')
    source = base / 'Win32-Console-0.10'
    perl = config.path('perl_root')
    env = dict(os.environ, SHELL=os.environ['ComSpec'])
    env['PATH'] = os.pathsep.join((str(perl / 'perl/bin'), str(perl / 'c/bin'), env['PATH']))
    commands = ([str(perl / 'perl/bin/perl.exe'), 'Makefile.PL', f'INSTALL_BASE={install}'],
                [str(perl / 'c/bin/dmake.exe')], [str(perl / 'c/bin/dmake.exe'), 'install'])
    for command in commands:
        result = subprocess.run(command, cwd=source, env=env, capture_output=True, text=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode:
            raise RuntimeError('Win32::Console installation failed:\n' + (result.stdout + result.stderr)[-3000:])


if __name__ == '__main__':
    ensure()
    print('The lab console dependency is ready.')
