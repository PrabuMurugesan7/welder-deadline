import os
import re
import tempfile
import json
import sys
sys.path.insert(0, os.path.dirname(__file__))
import DeadlineGlobals
from System.IO import Path
from Deadline.Scripting import PathUtils
from System.Collections.Specialized import StringCollection
from Deadline.Scripting import ClientUtils, RepositoryUtils
from DeadlineUI.Controls.Scripting.DeadlineScriptDialog import DeadlineScriptDialog

scriptDialog = None
context = {}
node_controls = []
configured_versions = []
VERSION = "0.1"

def get_configured_versions():
    config = RepositoryUtils.GetPluginConfig("Welder")
    path = RepositoryUtils.GetRepositoryFilePath("custom/plugins/Welder/Welder.param", True)
    with open(path, encoding="utf-8") as handle:
        keys = re.findall(r"^\[(RenderExecutable[0-9]+(?:_[0-9]+)+)\]$", handle.read(), re.MULTILINE)
    return [
        key[len("RenderExecutable"):].replace("_", ".")
        for key in keys if config.GetConfigEntryWithDefault(key, "").strip()
    ]


def __main__():
    global context, node_controls, configured_versions
    node_controls = []
    context = {}
    if os.environ.get("WELDER_DEADLINE_CONTEXT"):
        with open(os.environ["WELDER_DEADLINE_CONTEXT"], encoding="utf-8") as handle:
            context = json.load(handle)
    defaults = dict(DeadlineGlobals.DEFAULTS)
    defaults.update(context.get("defaults", {}))
    global scriptDialog
    configured_versions = get_configured_versions()
    app_name = os.environ.get("AYON_APP_NAME", "")
    app_version = re.fullmatch(r"welder/([0-9]+(?:[.-][0-9]+)+)", app_name)
    default_version = defaults.get("version") or (
        app_version[1].replace("-", ".") if app_version else ""
    )
    if not configured_versions:
        scriptDialog = DeadlineScriptDialog()
        scriptDialog.ShowMessageBox(
            "Configure at least one Welder version in Deadline Monitor before submitting.",
            "Welder Version Required",
        )
        return
    choices = configured_versions
    if default_version not in choices:
        default_version = choices[0]
    scriptDialog = DeadlineScriptDialog()
    scriptDialog.SetTitle( "Submit Welder Job To Deadline" )
    scriptDialog.SetIcon( scriptDialog.GetIcon( 'Welder' ) )

    scriptDialog.AddTabControl("Tabs", 0, 0)

    scriptDialog.AddTabPage("Job Options")
    scriptDialog.AddGrid()
    scriptDialog.AddControlToGrid( "Separator1", "SeparatorControl", "Job Description", 0, 0, colSpan=2 )

    scriptDialog.AddControlToGrid( "NameLabel", "LabelControl", "Job Name", 1, 0, "The name of your job. This is optional, and if left blank, it will default to 'Untitled'.", False )
    scriptDialog.AddControlToGrid( "NameBox", "TextControl", os.path.basename(context.get("scene", "")) or "Untitled", 1, 1 )

    scriptDialog.AddControlToGrid( "CommentLabel", "LabelControl", "Comment", 2, 0, "A simple description of your job. This is optional and can be left blank.", False )
    scriptDialog.AddControlToGrid( "CommentBox", "TextControl", "", 2, 1 )

    scriptDialog.AddControlToGrid( "DepartmentLabel", "LabelControl", "Department", 3, 0, "The department you belong to. This is optional and can be left blank.", False )
    scriptDialog.AddControlToGrid( "DepartmentBox", "TextControl", "", 3, 1 )
    scriptDialog.EndGrid()

    scriptDialog.AddGrid()
    scriptDialog.AddControlToGrid( "Separator2", "SeparatorControl", "Job Options", 0, 0, colSpan=3 )

    scriptDialog.AddControlToGrid( "PoolLabel", "LabelControl", "Pool", 1, 0, "The pool that your job will be submitted to.", False )
    scriptDialog.AddControlToGrid( "PoolBox", "PoolComboControl", "none", 1, 1 )

    scriptDialog.AddControlToGrid( "SecondaryPoolLabel", "LabelControl", "Secondary Pool", 2, 0, "The secondary pool lets you specify a Pool to use if the primary Pool does not have any available Workers.", False )
    scriptDialog.AddControlToGrid( "SecondaryPoolBox", "SecondaryPoolComboControl", "", 2, 1 )

    scriptDialog.AddControlToGrid( "GroupLabel", "LabelControl", "Group", 3, 0, "The group that your job will be submitted to.", False )
    scriptDialog.AddControlToGrid( "GroupBox", "GroupComboControl", "none", 3, 1 )

    scriptDialog.AddControlToGrid( "PriorityLabel", "LabelControl", "Priority", 4, 0, "A job can have a numeric priority ranging from 0 to 100, where 0 is the lowest priority and 100 is the highest priority.", False )
    scriptDialog.AddRangeControlToGrid( "PriorityBox", "RangeControl", RepositoryUtils.GetMaximumPriority() // 2, 0, RepositoryUtils.GetMaximumPriority(), 0, 1, 4, 1 )

    scriptDialog.AddControlToGrid( "TaskTimeoutLabel", "LabelControl", "Task Timeout", 5, 0, "The number of minutes a Worker has to render a task for this job before it requeues it. Specify 0 for no limit.", False )
    scriptDialog.AddRangeControlToGrid( "TaskTimeoutBox", "RangeControl", 0, 0, 1000000, 0, 1, 5, 1 )
    scriptDialog.AddSelectionControlToGrid( "AutoTimeoutBox", "CheckBoxControl", False, "Enable Auto Task Timeout", 5, 2, "If the Auto Task Timeout is properly configured in the Repository Options, then enabling this will allow a task timeout to be automatically calculated based on the render times of previous frames for the job. " )

    scriptDialog.AddControlToGrid( "ConcurrentTasksLabel", "LabelControl", "Concurrent Tasks", 6, 0, "The number of tasks that can render concurrently on a single Worker. This is useful if the rendering application only uses one thread to render and your Workers have multiple CPUs.", False )
    scriptDialog.AddRangeControlToGrid( "ConcurrentTasksBox", "RangeControl", 1, 1, 16, 0, 1, 6, 1 )
    scriptDialog.AddSelectionControlToGrid( "LimitConcurrentTasksBox", "CheckBoxControl", True, "Limit Tasks To Worker's Task Limit", 6, 2, "If you limit the tasks to a Worker's task limit, then by default, the Worker won't dequeue more tasks then it has CPUs. This task limit can be overridden for individual Workers by an administrator." )

    scriptDialog.AddControlToGrid( "MachineLimitLabel", "LabelControl", "Machine Limit", 7, 0, "", False )
    scriptDialog.AddRangeControlToGrid( "MachineLimitBox", "RangeControl", 0, 0, 1000000, 0, 1, 7, 1 )
    scriptDialog.AddSelectionControlToGrid( "IsBlacklistBox", "CheckBoxControl", False, "Machine List Is A Deny List", 7, 2, "" )

    scriptDialog.AddControlToGrid( "MachineListLabel", "LabelControl", "Machine List", 8, 0, "Use the Machine Limit to specify the maximum number of machines that can render your job at one time. Specify 0 for no limit.", False )
    scriptDialog.AddControlToGrid( "MachineListBox", "MachineListControl", "", 8, 1, colSpan=2 )

    scriptDialog.AddControlToGrid( "LimitGroupLabel", "LabelControl", "Limits", 9, 0, "The Limits that your job requires.", False )
    scriptDialog.AddControlToGrid( "LimitGroupBox", "LimitGroupControl", "", 9, 1, colSpan=2 )

    scriptDialog.AddControlToGrid( "DependencyLabel", "LabelControl", "Dependencies", 10, 0, "Specify existing jobs that this job will be dependent on. This job will not start until the specified dependencies finish rendering. ", False )
    scriptDialog.AddControlToGrid( "DependencyBox", "DependencyControl", "", 10, 1, colSpan=2 )

    scriptDialog.AddControlToGrid( "OnJobCompleteLabel", "LabelControl", "On Job Complete", 11, 0, "If desired, you can automatically archive or delete the job when it completes. ", False )
    scriptDialog.AddControlToGrid( "OnJobCompleteBox", "OnJobCompleteControl", "Nothing", 11, 1 )
    scriptDialog.AddSelectionControlToGrid( "SubmitSuspendedBox", "CheckBoxControl", False, "Submit Job As Suspended", 11, 2, "If enabled, the job will submit in the suspended state. This is useful if you don't want the job to start rendering right away. Just resume it from the Monitor when you want it to render. " )
    scriptDialog.EndGrid()

    scriptDialog.AddGrid()
    scriptDialog.AddControlToGrid("Separator3", "SeparatorControl", "Welder Options", 0, 0, colSpan=2)
    scriptDialog.AddControlToGrid("SceneLabel", "LabelControl", "Welder File", 1, 0)
    scriptDialog.AddSelectionControlToGrid("SceneBox", "FileBrowserControl", context.get("scene", ""), "Welder Files (*.weld)", 1, 1)
    scriptDialog.AddControlToGrid("FramesLabel", "LabelControl", "Frame List", 2, 0)
    scriptDialog.AddControlToGrid("FramesBox", "TextControl", context.get("frames", ""), 2, 1)
    scriptDialog.AddControlToGrid("ChunkLabel", "LabelControl", "Frames Per Task", 3, 0)
    scriptDialog.AddRangeControlToGrid("ChunkSizeBox", "RangeControl", int(defaults.get("chunk", 5)), 1, 1000000, 0, 1, 3, 1)
    scriptDialog.AddControlToGrid("VersionLabel", "LabelControl", "Welder Version", 4, 0)
    scriptDialog.AddComboControlToGrid("VersionBox", "ComboControl", default_version, tuple(choices), 4, 1)
    scriptDialog.EndGrid()
    scriptDialog.EndTabPage()
    scriptDialog.AddTabPage("Advanced Options")
    scriptDialog.AddGrid()
    for row, key, label in [(0,"WriteNode","Write Node(s) To Render"),(1,"Output","Output File Pattern (optional)")]:
        scriptDialog.AddControlToGrid(key+"Label", "LabelControl", label, row, 0)
        scriptDialog.AddControlToGrid(key+"Box", "TextControl", "", row, 1)
    for row, key, label, maximum in [(2,"Threads","Render Threads",1024),(3,"Cache","Cache Memory (MB)",1048576)]:
        scriptDialog.AddControlToGrid(key+"Label", "LabelControl", label, row, 0)
        scriptDialog.AddRangeControlToGrid(key+"Box", "RangeControl", 0, 0, maximum, 0, 1, row, 1)
    scriptDialog.AddSelectionControlToGrid("NoGPUBox", "CheckBoxControl", False, "Disable GPU", 4, 0)
    scriptDialog.AddSelectionControlToGrid("ContinueBox", "CheckBoxControl", False, "Continue On Error", 5, 0)
    scriptDialog.AddSelectionControlToGrid("MovieBox", "CheckBoxControl", False, "Is Movie Render", 6, 0)
    scriptDialog.AddControlToGrid("ScaleLabel", "LabelControl", "Render Scale", 7, 0)
    scriptDialog.AddComboControlToGrid("ScaleBox", "ComboControl", "1.0", ("1.0", "0.5", "0.25"), 7, 1)
    scriptDialog.AddSelectionControlToGrid("ReloadBox", "CheckBoxControl", False, "Reload Plugin Between Tasks", 8, 0, colSpan=2)
    if context:
        separate_control = scriptDialog.AddSelectionControlToGrid("SeparateBox", "CheckBoxControl", False, "Submit Write Nodes As Separate Jobs", 9, 0, colSpan=2)
        chain = scriptDialog.AddSelectionControlToGrid("ChainBox", "CheckBoxControl", False, "Set Dependencies Based on Write Node List Order", 10, 0, colSpan=2)
        scriptDialog.SetEnabled("ChainBox", False)
        separate_control.ValueModified.connect(lambda *args: scriptDialog.SetEnabled("ChainBox", bool(scriptDialog.GetValue("SeparateBox"))))
        for i, item in enumerate(context.get("nodes", [])):
            key = "NodeBox%d" % i
            scriptDialog.AddSelectionControlToGrid(key, "CheckBoxControl", True, item[0], 11+i*2, 0, colSpan=2)
            scriptDialog.AddControlToGrid("NodePath%d" % i, "LabelControl", item[1], 12+i*2, 0, colSpan=2)
            node_controls.append((key, item))
        scriptDialog.SetEnabled("WriteNodeBox", False)
        scriptDialog.SetEnabled("OutputBox", False)
        scriptDialog.SetEnabled("SceneBox", False)
    scriptDialog.EndGrid()
    scriptDialog.EndTabPage()
    scriptDialog.EndTabControl()
    scriptDialog.AddGrid()
    scriptDialog.AddHorizontalSpacerToGrid("Spacer", 0, 0)
    button = scriptDialog.AddControlToGrid("SubmitButton", "ButtonControl", "Submit", 0, 1, expand=False)
    button.ValueModified.connect(submit)
    close = scriptDialog.AddControlToGrid("CloseButton", "ButtonControl", "Close", 0, 2, expand=False)
    close.ValueModified.connect(scriptDialog.closeEvent)
    scriptDialog.EndGrid()
    mapping = dict(department="DepartmentBox", pool="PoolBox", secondary="SecondaryPoolBox", group="GroupBox", priority="PriorityBox", timeout="TaskTimeoutBox", auto_timeout="AutoTimeoutBox", concurrent="ConcurrentTasksBox", limit_cpu="LimitConcurrentTasksBox", machine_limit="MachineLimitBox", deny="IsBlacklistBox", machines="MachineListBox", limits="LimitGroupBox", chunk="ChunkSizeBox", threads="ThreadsBox", cache="CacheBox", cpu="NoGPUBox", cont="ContinueBox", reload_plugin="ReloadBox", scale="ScaleBox")
    if context: mapping["separate"] = "SeparateBox"
    for key, control in mapping.items():
        if key in defaults:
            value = defaults[key]
            if key == "priority": value = min(int(value), RepositoryUtils.GetMaximumPriority())
            scriptDialog.SetValue(control, value)
    settings = tuple(control for key, control in mapping.items() if key not in ("department", "chunk"))
    settings_path = Path.Combine(ClientUtils.GetUsersSettingsDirectory(), "WelderNativeSettings.ini")
    scriptDialog.LoadSettings(settings_path, settings)
    scriptDialog.EnabledStickySaving(settings, settings_path)
    if context:
        for key, value in context.get("overrides", {}).items():
            if key in mapping: scriptDialog.SetValue(mapping[key], value)
        scriptDialog.SetEnabled("ChainBox", bool(scriptDialog.GetValue("SeparateBox")))
    scriptDialog.ShowDialog(bool(context))

def submit(*args):
    v = scriptDialog.GetValue
    ids = []
    try:
        version = str(v('VersionBox')).strip()
        if version not in configured_versions:
            raise ValueError('Select a configured Welder version.')
        scene = str(v('SceneBox')).strip()
        frames = str(v('FramesBox')).strip()
        match = re.fullmatch(r'(-?\d+)(?:-(-?\d+))?', frames)
        if not os.path.isfile(scene) or not scene.lower().endswith('.weld'):
            raise ValueError('Select a saved shared .weld file.')
        if not match or int(match[2] or match[1]) < int(match[1]):
            raise ValueError('Enter a continuous integer frame range.')
        first, last = int(match[1]), int(match[2] or match[1])
        if context:
            selected = [tuple(item) for key,item in node_controls if v(key)]
        else:
            names = str(v('WriteNodeBox')).strip().split(',')
            output = str(v('OutputBox')).strip()
            selected = [(name.strip(), output if i == 0 else '') for i,name in enumerate(names)]
        if not selected or any(not n or any(c in n for c in ('"', ',', '\n', '\r')) for n,_ in selected):
            raise ValueError('Select valid Write nodes.')
        movie_ext = ('.mov','.mp4','.mkv','.avi')
        for n, output in selected:
            if output and not os.path.isabs(output): raise ValueError('Use absolute output paths.')
            if output and last > first and not re.search(r'#+|%0?\d*d', output) and os.path.splitext(output)[1].lower() not in movie_ext and not v('MovieBox'):
                raise ValueError('Multi-frame image output needs frame padding: ' + output)
        separate = bool(context and v('SeparateBox'))
        batches = [[item] for item in selected] if separate else [selected]
        for batch in batches:
            nodes = ','.join(n for n,_ in batch)
            movie = bool(v('MovieBox')) or any(os.path.splitext(out)[1].lower() in movie_ext for _,out in batch)
            job = dict(Plugin='Welder', Frames=frames, ChunkSize=last-first+1 if movie else v('ChunkSizeBox'))
            for key, control in [('Name','Name'),('Comment','Comment'),('Department','Department'),('Pool','Pool'),('SecondaryPool','SecondaryPool'),('Group','Group'),('Priority','Priority'),('TaskTimeoutMinutes','TaskTimeout'),('EnableAutoTimeout','AutoTimeout'),('ConcurrentTasks','ConcurrentTasks'),('LimitConcurrentTasksToNumberOfCpus','LimitConcurrentTasks'),('MachineLimit','MachineLimit'),('LimitGroups','LimitGroup'),('JobDependencies','Dependency'),('OnJobComplete','OnJobComplete')]:
                job[key] = v(control+'Box')
            job['Name'] = str(job['Name']).strip() or 'Untitled'
            if separate:
                job['BatchName'] = job['Name']; job['Name'] += ' - ' + nodes
                if v('ChainBox') and ids: job['JobDependencies'] = ','.join(filter(None,[str(job['JobDependencies']).strip(),ids[-1][1]]))
            if movie: job.update(ConcurrentTasks=1, MachineLimit=1)
            if v('SubmitSuspendedBox'): job['InitialStatus']='Suspended'
            job['Blacklist' if v('IsBlacklistBox') else 'Whitelist'] = v('MachineListBox')
            job['ForceReloadPlugin'] = v('ReloadBox')
            for i, (_,output) in enumerate((item for item in batch if item[1])):
                job['OutputDirectory%d'%i]=os.path.dirname(output)
                job['OutputFilename%d'%i]=re.sub(r'%0?(\d*)d',lambda m:'#'*int(m[1] or 1),os.path.basename(output))
            plugin = dict(SceneFile=scene,WriteNode=nodes,Threads=v('ThreadsBox'),CacheMB=v('CacheBox'),NoGPU=v('NoGPUBox'),ContinueOnError=v('ContinueBox'),Scale=v('ScaleBox'))
            plugin['Version'] = version
            with tempfile.TemporaryDirectory() as folder:
                paths = StringCollection()
                for filename, data in [('job.txt',job),('plugin.txt',plugin)]:
                    path=os.path.join(folder,filename)
                    with open(path,'w',encoding='utf-8') as f:
                        for key,value in data.items():
                            if '\n' in str(value) or '\r' in str(value): raise ValueError('Invalid multiline value')
                            f.write('{}={}\n'.format(key,value))
                    paths.Add(path)
                result = str(ClientUtils.ExecuteCommandAndGetOutput(paths))
            found = re.search(r'(?im)^JobID\s*=\s*(\S+)', result)
            if not found: raise RuntimeError('Submission not confirmed: '+result)
            ids.append((nodes,found[1]))
        scriptDialog.ShowMessageBox('\n'.join('%s: %s'%item for item in ids), 'Submission Results')
        if context: scriptDialog.SetEnabled("SubmitButton", False)
    except Exception as exc:
        scriptDialog.ShowMessageBox(str(exc)+'\nConfirmed jobs:\n'+'\n'.join('%s: %s'%item for item in ids), 'Submission Error')
