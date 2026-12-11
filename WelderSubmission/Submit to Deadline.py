"""Lightweight Welder Scripts menu launcher. No repository path is hardcoded."""
import os
import runpy
import shutil
import subprocess
import traceback


def deadline_command():
    root = os.environ.get('DEADLINE_PATH', '')
    names = ['deadlinecommand.exe', 'deadlinecommand']
    candidates = ([os.path.join(root, n) for n in names] if root else [])
    candidates += [shutil.which(n) for n in names]
    candidates.append(r'C:\Program Files\Thinkbox\Deadline10\bin\deadlinecommand.exe')
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    raise RuntimeError('Deadline Client not found. Set DEADLINE_PATH.')


def launch():
    command = deadline_command()
    relative = os.path.join('custom', 'submission', 'Welder', 'Main')
    errors = []
    for args, suffix in [(['-GetRepositoryPath', 'custom/submission/Welder/Main'], ''),
                         (['-GetRepositoryPath', ''], relative)]:
        try:
            result = subprocess.check_output([command] + args, stderr=subprocess.STDOUT,
                text=True, errors='replace', timeout=30,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).strip()
            directory = os.path.join(result, suffix) if suffix else result
            script = os.path.join(directory, 'SubmitWelderToDeadline.py')
            if os.path.isfile(script):
                import sys
                sys.path.insert(0, directory)
                try:
                    runpy.run_path(script, run_name='__main__')
                finally:
                    sys.path.remove(directory)
                return
            errors.append(result)
        except (OSError, subprocess.SubprocessError) as exc:
            errors.append(str(exc))
    raise RuntimeError('Cannot locate custom/submission/Welder/Main on Deadline Repository.\n' + '\n'.join(errors))


def main():
    try:
        launch()
    except Exception as exc:
        traceback.print_exc()
        try:
            from PySide6 import QtWidgets
            app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
            QtWidgets.QMessageBox.critical(None, 'Welder Deadline launcher', str(exc))
        except ImportError:
            raise RuntimeError('PySide6 is required in the Welder Python interpreter.') from exc


if __name__ == '__main__':
    main()
