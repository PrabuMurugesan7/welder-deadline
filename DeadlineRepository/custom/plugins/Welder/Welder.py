#!/usr/bin/env python3
from __future__ import absolute_import
import sys
from Deadline.Plugins import DeadlinePlugin, PluginType
from Deadline.Scripting import RepositoryUtils
import os
import re


def GetDeadlinePlugin():
    return WelderPlugin()


def CleanupDeadlinePlugin(plugin):
    plugin.Cleanup()


class WelderPlugin(DeadlinePlugin):
    def __init__(self):
        if sys.version_info[0] >= 3:
            super(WelderPlugin, self).__init__()
        self.InitializeProcessCallback += self.InitializeProcess
        self.RenderExecutableCallback += self.RenderExecutable
        self.RenderArgumentCallback += self.RenderArgument
        self.StartupDirectoryCallback += self.StartupDirectory

    def InitializeProcess(self):
        self.PluginType = PluginType.Simple
        self.StdoutHandling = True
        self.SingleFramesOnly = False
        self.completed = set()
        self.AddStdoutHandlerCallback(r'^frame\s+(-?\d+)\s+(.+?)\s+[\d.]+\s+ms\s*$').HandleCallback += self.HandleFrame
        self.AddStdoutHandlerCallback(r'^done:.*').HandleCallback += self.HandleDone

    def RenderExecutable(self):
        version = self.GetPluginInfoEntryWithDefault('Version', '').strip()
        if not version:
            self.FailRender("This job has no Welder Version. Resubmit it with a configured version.")
            return ""

        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", version):
            self.FailRender("Invalid Welder Version: {}. Use a dotted executable version.".format(version))
            return ""

        key = "RenderExecutable" + version.replace(".", "_")
        if not self.GetConfigEntryWithDefault(key, "").strip():
            self.FailRender("Configure the Welder {} Render Executable in Deadline Monitor.".format(version))
            return ""
        return self.GetRenderExecutable(key, "Welder " + version)

    def StartupDirectory(self):
        return os.path.dirname(self.RenderExecutable())

    def RenderArgument(self):
        self.completed.clear()
        scene = RepositoryUtils.CheckPathMapping(self.GetPluginInfoEntry('SceneFile'))
        node = self.GetPluginInfoEntry('WriteNode')
        if any(c in node for c in ('"', '\n', '\r')) or not all(node.split(',')):
            self.FailRender('Invalid Write node name')
        args = 'render "{}" -f {}-{} -w "{}" -v'.format(scene, self.GetStartFrame(), self.GetEndFrame(), node)
        for key, flag in [('Threads', '-t'), ('CacheMB', '--cache-mb')]:
            value = int(self.GetPluginInfoEntryWithDefault(key, '0'))
            if value > 0:
                args += ' {} {}'.format(flag, value)
        if self.GetBooleanPluginInfoEntryWithDefault('NoGPU', False):
            args += ' --no-gpu'
        if self.GetBooleanPluginInfoEntryWithDefault('ContinueOnError', False):
            args += ' --continue'
        scale = self.GetPluginInfoEntryWithDefault('Scale', '1.0')
        if scale not in ('1.0', '0.5', '0.25'):
            self.FailRender('Invalid render scale')
        args += ' --scale ' + scale
        return args

    def HandleFrame(self):
        self.completed.add((int(self.GetRegexMatch(1)), self.GetRegexMatch(2)))
        total = (self.GetEndFrame() - self.GetStartFrame() + 1) * len(self.GetPluginInfoEntry('WriteNode').split(','))
        self.SetProgress(min(99.0, 100.0 * len(self.completed) / max(1, total)))
        self.SetStatusMessage('Rendered frame {}'.format(self.GetRegexMatch(1)))

    def HandleDone(self):
        if len(self.completed) >= (self.GetEndFrame() - self.GetStartFrame() + 1) * len(self.GetPluginInfoEntry('WriteNode').split(',')):
            self.SetProgress(100.0)

    def Cleanup(self):
        for handler in self.StdoutHandlers:
            del handler.HandleCallback
        del self.InitializeProcessCallback
        del self.RenderExecutableCallback
        del self.RenderArgumentCallback
        del self.StartupDirectoryCallback
