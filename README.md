# Welder Deadline Integration

Submit Welder compositions to a Deadline 10 render farm from Welder’s **Scripts** menu or from Deadline Monitor. Both entry points use the same Deadline submission dialog. Deadline Workers render jobs with the Welder command-line executable for the selected version.

## Install on the farm

1. Copy the contents of [DeadlineRepository](DeadlineRepository/) into the existing Deadline Repository root. Merge its `custom` directory with the repository’s `custom` directory so these paths exist:

   | Path relative to the Deadline Repository root | Purpose |
   | --- | --- |
   | `custom/plugins/Welder/` | Worker render plugin, executable settings, job properties, and icon |
   | `custom/scripts/Submission/WelderSubmission.py` | Deadline Monitor submission entry point |
   | `custom/submission/Welder/Main/` | Welder bridge, shared dialog, submission defaults, and sanity-check hook |
   | `custom/submission/Welder/Client/` | Alternate standalone launcher for the Welder-side bridge |

2. In Deadline Monitor, open **Tools → Configure Plugins → Welder**. Set the full path to the Welder CLI executable for each version you want to offer. The supplied configuration has entries for **0.2.6**, **0.3.2**, and **0.3.3**. Enter alternate Worker paths on separate lines when needed. The dialog lists only versions with a configured path.
3. Make sure the submitting workstation can reach the Deadline Repository and the Workers can read the saved composition and its input media and write to the output directories. Use shared storage and configure Deadline path mapping for the scene path when submitters and Workers see it differently.

## Add Submit to Deadline to Welder

1. Install and connect the Deadline Client on the Welder workstation. The launcher looks for `deadlinecommand` in `DEADLINE_PATH`, on `PATH`, and in the standard Windows Deadline 10 installation directory.
2. Copy [Submit to Deadline.py](WelderSubmission/Submit%20to%20Deadline.py) from [WelderSubmission](WelderSubmission/) into your Welder scripts folder. For example, the deployed file may be `L:\Scripts\welder\WelderDeadlineSubmission\Submit to Deadline.py`.
3. Set `WELDER_SCRIPT_PATH` to the **folder containing the script** in the environment that launches Welder. For example, in PowerShell:

   ```powershell
   $env:WELDER_SCRIPT_PATH = 'L:\Scripts\welder\WelderDeadlineSubmission'
   ```

   Start Welder from that PowerShell session, or set the variable in your workstation or studio launcher environment and relaunch Welder.
4. In Welder, open **Scripts → Submit to Deadline**. The launcher asks the Deadline Client for the connected Repository path and loads the submitter from there.

## Submit a render

### From Welder

Save the composition as a shared `.weld` file and make sure it has at least one enabled Write node with an output path. The submitter saves the composition and opens the Deadline dialog with its frame range, eligible Write nodes, and output paths. Select the nodes to render under **Advanced Options**. You can render them together in one job or submit one job per Write node. With separate jobs, you can chain each job to the previous one in the displayed node order.

### From Deadline Monitor

Open **Submit → Welder Submission**. Browse to the saved `.weld` file, enter a single integer frame or a continuous integer range such as `1001-1100`, and enter the Write node names separated by commas. The optional **Output File Pattern** records output information for the first listed node in Deadline. The Write nodes in the composition determine where Welder renders.

### Job and render options

- **Scheduling and routing.** Set the job name, comment, department, pools, group, priority, timeouts, concurrent tasks, Worker limits, machine allow or deny lists, job dependencies, and completion action. You can also submit suspended or reload the plugin between tasks.
- **Rendering.** Select a configured Welder version and set frames per task, render threads, cache memory, GPU usage, continue-on-error behavior, and render scale (100%, 50%, or 25%). The default chunk size is five frames.
- **Image sequences.** Use absolute output paths. Multi-frame image outputs require frame padding such as `shot.####.exr` or `shot.%04d.exr` when an output pattern is supplied to the dialog.
- **Movies.** Select **Is Movie Render** for an output the submitter doesn’t detect as a movie. It detects `.mov`, `.mp4`, `.mkv`, and `.avi` from the supplied output paths. Movie jobs use the full range in one task and are limited to one Worker and one concurrent task.
- **Results.** The dialog reports the Deadline job ID for each confirmed submission. If a later submission fails, it also lists the jobs already confirmed.

## How it works

The Welder launcher locates the repository-side bridge with `deadlinecommand`. The bridge reads the active composition and farm settings, runs the studio sanity-check hook, and starts the native Deadline dialog with that context. Deadline Monitor starts the same dialog with manual inputs. The dialog submits jobs that reference the shared scene path, and the Worker plugin applies Deadline path mapping to that path, runs the version-specific Welder CLI for the task’s frame range and Write nodes, and uses Welder’s console output to report progress.

[DeadlineGlobals.py](DeadlineRepository/custom/submission/Welder/Main/DeadlineGlobals.py) defines shared defaults. The dialog remembers selected settings per Deadline user. [CustomSanityChecks.py](DeadlineRepository/custom/submission/Welder/Main/CustomSanityChecks.py) can change defaults or cancel an in-Welder submission before the dialog opens.

## Verify the installation

Submit a small image-sequence job from Welder. Confirm that the dialog lists the configured version and Write node, Deadline returns a job ID, and a Worker reports progress and writes the expected frames. To verify the Monitor entry point, submit the same scene and node with a short frame range from Monitor.

| Symptom | What to check |
| --- | --- |
| **Submit to Deadline** is missing in Welder | Check that `WELDER_SCRIPT_PATH` points to the folder containing the script and that Welder inherited the variable at launch. |
| The launcher cannot find Deadline or the submission scripts | Check `DEADLINE_PATH` or `PATH`, the client’s Repository connection, and the deployed `custom/submission/Welder/Main/` files. |
| No Welder version appears | Configure at least one Welder CLI path in Deadline Monitor. If a job fails at startup, check that the selected version’s executable is available on that Worker. |
| The Worker cannot open a scene or write frames | Check shared paths, Deadline scene path mapping, and the Worker account’s access to the inputs and output directory. |
