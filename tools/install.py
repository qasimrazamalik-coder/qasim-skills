#!/usr/bin/env python3
"""Make "use the required skills" work in Codex, Claude Code, Gemini CLI and other agents on this computer.
Copies ONE small skill into each tool's skills folder and points it at this library.
Your other skills are not touched. An older copy of the same skill is backed up first."""
import os, sys, shutil, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = 'use-all-required-skills'
HOME = os.path.expanduser('~')
TARGETS = [('Codex, Gemini CLI and other agents', os.path.join(HOME, '.agents', 'skills')),
           ('Claude Code', os.path.join(HOME, '.claude', 'skills'))]


def main():
    src, ok = os.path.join(ROOT, 'skills', NAME), True
    for label, folder in TARGETS:
        dst = os.path.join(folder, NAME)
        try:
            os.makedirs(folder, exist_ok=True)
            if os.path.lexists(dst):
                backup = os.path.join(ROOT, '_backup', time.strftime('%Y%m%d-%H%M%S') + '-' + os.path.basename(os.path.dirname(folder)).strip('.'))
                os.makedirs(backup, exist_ok=True)
                shutil.move(dst, os.path.join(backup, NAME))
                print('Old copy saved in ' + backup)
            shutil.copytree(src, dst)
            with open(os.path.join(dst, 'library-path.txt'), 'w', encoding='utf-8') as f:
                f.write(ROOT + '\n')
            print('OK      %s: %s' % (label, dst))
        except OSError as e:
            ok = False
            print('FAILED  %s: %s' % (label, e))
    print('\nDone. Restart Codex or Claude Code, then say: use the required skills' if ok else '\nSome steps failed. See above.')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
