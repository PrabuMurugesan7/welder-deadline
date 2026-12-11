"""Welder bridge to Deadline native submission dialog (v0.1)."""
import os
import json
import shutil
import subprocess
import tempfile
import welder
import DeadlineGlobals
import CustomSanityChecks

def deadline_command():
    root = os.environ.get('DEADLINE_PATH', '')
    candidates = [os.path.join(root, 'deadlinecommand.exe'), os.path.join(root, 'deadlinecommand'), shutil.which('deadlinecommand'), r'C:\Program Files\Thinkbox\Deadline10\bin\deadlinecommand.exe']
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    raise RuntimeError('Deadline Client not found. Set DEADLINE_PATH.')


def call(*args):
    return subprocess.check_output([deadline_command(), *args], stderr=subprocess.STDOUT, text=True, errors='replace', timeout=120, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def SubmitToDeadline():
    comp = welder.comp()
    if not comp.path:
        raise RuntimeError('Save the composition first.')
    def integer(value):
        n = float(value)
        if not n.is_integer(): raise RuntimeError('Deadline requires integer frames.')
        return int(n)
    nodes = [(str(node.name), str(node['file'].value)) for node in comp.nodes(type='Write') if not node.disabled and node['file'].value]
    if not nodes: raise RuntimeError('No enabled Write nodes with output paths.')
    farm_result = json.loads(call('-prettyJSON', '-GetSubmissionInfo', 'Pools', 'Groups', 'MaxPriority'))
    if not farm_result.get('ok'): raise RuntimeError(str(farm_result.get('result')))
    defaults = dict(DeadlineGlobals.DEFAULTS)
    original = dict(defaults)
    if not CustomSanityChecks.RunSanityCheck(comp, defaults, farm_result['result']): return
    comp.save()
    context = dict(scene=str(comp.path), frames='{}-{}'.format(integer(comp.first_frame), integer(comp.last_frame)), nodes=nodes, defaults=defaults, overrides={k:v for k,v in defaults.items() if original.get(k)!=v})
    native = os.path.join(os.path.dirname(__file__), 'WelderNativeSubmission.py')
    with tempfile.TemporaryDirectory(prefix='welder_deadline_') as folder:
        path = os.path.join(folder,'context.json')
        with open(path,'w',encoding='utf-8') as handle: json.dump(context,handle)
        env = dict(os.environ, WELDER_DEADLINE_CONTEXT=path)
        env.pop('QT_PLUGIN_PATH',None); env.pop('QT_QPA_PLATFORM_PLUGIN_PATH',None)
        env.pop('PYTHONHOME',None); env.pop('PYTHONPATH',None)
        result = subprocess.run([deadline_command(), '-ExecuteScript', native], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.stdout: print(result.stdout)
        if result.returncode: raise RuntimeError('Deadline native dialog failed: '+result.stdout)

if __name__ == '__main__':
    SubmitToDeadline()
