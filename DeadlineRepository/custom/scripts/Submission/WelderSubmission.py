"""Deadline Monitor entry point; shares native UI with Welder."""
import os
import sys
from Deadline.Scripting import RepositoryUtils

def __main__():
    path = RepositoryUtils.GetRepositoryFilePath("submission/Welder/Main/WelderNativeSubmission.py", True)
    if not os.path.isfile(path):
        path = RepositoryUtils.GetRepositoryFilePath("custom/submission/Welder/Main/WelderNativeSubmission.py", True)
    directory = os.path.dirname(path)
    sys.path.insert(0, directory)
    import WelderNativeSubmission
    WelderNativeSubmission.__main__()
