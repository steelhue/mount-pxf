"""Mount drive.

Drive mounting utility for the PXF pipeline.
"""

import base64
import subprocess
import sys
from pathlib import Path

import click

# ------------------------------- DEFAULTS -----------------------------------

DEFAULT_DRIVE = "X:"
DEFAULT_BOX_PATH = Path.home() / "Box" / "PXF"  # ~/Box/PXF
LAB_BOX_PATH = Path("F:/Box/PXF")  # Lab machines
TASK_NAME = "PXF_Drive_Mount"


# ------------------------------- METHODS ------------------------------------

def is_task_registered(task_name):
    """Check whether a scheduled task already exists.

    Args:
        task_name (str): The name of the task to check.

    Returns:
        bool: True if the task exists, False otherwise.
    """
    result = subprocess.run(
        ["schtasks", "/query", "/tn", task_name],
        capture_output=True
    )
    return result.returncode == 0


def register_task(mount_exe_path, device_type, task_name, drive_letter):
    """Register mount_drive.exe as a Windows Scheduled Task.

    Args:
        mount_exe_path (str): Full path to mount_drive.exe.
        device_type (str): Either 'personal' or 'lab'.
        task_name (str): The name to register.

    Returns:
        bool: True if registration succeeded, False otherwise.
    """
    start_in = Path(mount_exe_path).parent

    if device_type == "personal":
        trigger = (
            # Fire at system startup
            "$trigger = New-ScheduledTaskTrigger -AtStartup; "
            # Wait 2 minutes before running (lets Box sync in first)
            "$trigger.Delay = 'PT2M'; "
        )

        ps_cmd = (
            # EXE to run
            f"$action = New-ScheduledTaskAction -Execute '{mount_exe_path}' "
            # Working dir + trigger defined above
            f"-WorkingDirectory '{start_in}'; {trigger} "
            # Task settings
            f"$set = New-ScheduledTaskSettingsSet -ExecutionTimeLimit "
            # 2 min time limit, skip if already running
            f"(New-TimeSpan -Minutes 2) -MultipleInstances IgnoreNew; "
            # Run even on battery power
            f"$set.DisallowStartIfOnBatteries = [bool]$false; "
            # Don't stop if switching to battery
            f"$set.StopIfGoingOnBatteries = [bool]$false; "
            # Run as current user
            f"$pri = New-ScheduledTaskPrincipal -UserId $env:USERNAME "
            # # Interactive session, no elevation needed
            f"-LogonType Interactive -RunLevel Limited; "
            # Register the task
            f"Register-ScheduledTask -TaskName '{task_name}' -Action $action "
            # Force overwrites existing task
            f"-Trigger $trigger -Settings $set -Principal $pri -Force"
        )
    else:
        trigger = (
            # Fire when the user logs in
            "$trigger = New-ScheduledTaskTrigger -AtLogOn "
            # Scope to the current user only
            "-User $env:USERNAME; "
            # Wait 2 minutes before running (lets Box sync in first)
            "$trigger.Delay = 'PT2M'; "
        )

        execute_cmd = f"{mount_exe_path} --lab --drive {drive_letter}"

        ps_cmd = (
            # EXE to run
            f"$action = New-ScheduledTaskAction -Execute '{execute_cmd}' "
            # Working dir + trigger defined above
            f"-WorkingDirectory '{start_in}'; {trigger} "
            # Task settings
            f"$set = New-ScheduledTaskSettingsSet -ExecutionTimeLimit "
            # 2 min time limit, skip if already running
            f"(New-TimeSpan -Minutes 2) -MultipleInstances IgnoreNew; "
            # Run even on battery power
            f"$set.DisallowStartIfOnBatteries = [bool]$false; "
            # Don't stop if switching to battery
            f"$set.StopIfGoingOnBatteries = [bool]$false; "
            # Run as current user
            f"$pri = New-ScheduledTaskPrincipal -UserId $env:USERNAME "
            # # Interactive session, no elevation needed
            f"-LogonType Interactive -RunLevel Limited; "
            # Register the task
            f"Register-ScheduledTask -TaskName '{task_name}' -Action $action "
            # Force overwrites existing task
            f"-Trigger $trigger -Settings $set -Principal $pri -Force"
        )

    # Encode as Base64 UTF-16LE — avoids all quote escaping issues
    encoded = base64.b64encode(ps_cmd.encode("utf-16-le")).decode("ascii")

    register_task_elevate_cmd = (
        f"Start-Process powershell -Verb RunAs -Wait "
        f"-ArgumentList '-NoProfile -EncodedCommand {encoded}'"
    )

    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", register_task_elevate_cmd],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        err_msg = f"[ERROR] Failed to register task: {result.stderr.strip()}"
        click.secho(err_msg, fg="red")
        return False

    success_msg = f"[SUCCESS] Task '{task_name}' registered as {device_type}."
    click.secho(success_msg, fg="green")
    return True


def delete_task():
    """Delete the automation task in Task Scheduler."""
    ps_cmd = (
        f"Unregister-ScheduledTask -TaskName '{TASK_NAME}' -Confirm:$false "
    )

    # Encode as Base64 UTF-16LE — avoids all quote escaping issues
    encoded = base64.b64encode(ps_cmd.encode("utf-16-le")).decode("ascii")

    elevate_cmd = (
        f"Start-Process powershell -Verb RunAs -Wait "
        f"-ArgumentList '-NoProfile -EncodedCommand {encoded}'"
    )

    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", elevate_cmd],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        click.secho(
            f"[ERROR] Failed to remove task: {result.stderr.strip()}", fg="red"
            )
        return False

    click.secho(f"[SUCCESS] Task '{TASK_NAME}' removed.", fg="green")
    return True


def mount_drive(box_path, drive_letter):
    """Mount the given Box/PXF folder path to the specified drive letter.

    Uses the Windows subst command. Removes any existing mapping first.

    Args:
        box_path (str): The local folder path to mount.
        drive_letter (str): The drive letter to mount to (e.g. 'X:').

    Returns:
        bool: True if the mount succeeded, False otherwise.
    """
    subprocess.run(["subst", drive_letter, "/d"], capture_output=True)

    result = subprocess.run(
        ["subst", drive_letter, box_path],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        click.secho(f"[ERROR] Mount failed: {result.stderr.strip()}", fg="red")
        return False

    msg = f"[SUCCESS] '{box_path}' is now mounted as {drive_letter}"
    click.secho(msg, fg="green")
    return True


def unmount_drive(drive_letter):
    """Unmount the current drive."""
    drive_str = str(drive_letter)
    if Path(drive_letter).exists():
        subprocess.run(["subst", drive_str, "/d"], capture_output=True)
        return True
    return False


@click.command()
@click.option(
    "--lab",
    is_flag=True,
    default=False,
    help="Lab device — trigger at Logon, default path F:/Box/PXF."
)
@click.option(
    "--persistent",
    is_flag=True,
    default=False,
    help="Task schedure automation"
)
@click.option(
    "--unpersist",
    is_flag=True,
    default=False,
    help="Delete Task scheduler automation"
)
@click.option(
    "--pxf-dir",
    default=None,
    type=click.Path(file_okay=False),
    help="Override the Box/PXF folder path."
)
@click.option(
    "--drive",
    default=DEFAULT_DRIVE,
    help="Drive letter to mount"
)
@click.option(
    "--unmount",
    is_flag=True,
    default=False,
    help="Flag for unmounting box drive"
)
def main(lab: bool, persistent: bool, unpersist: bool, pxf_dir: str,
         drive: str, unmount: bool):
    """Mount drive utility for the PXF pipeline."""
    drive_letter = Path(drive.upper()).drive
    if not drive_letter or not drive_letter[0].isalpha():
        err = f"'{drive}' is not a valid drive letter. Use format: X:"
        raise click.BadParameter(err)

    if not unmount:
        click.secho(f"Using drive: {drive_letter}", fg="green")

        if pxf_dir:
            pxf_path = Path(pxf_dir)
        elif lab:
            pxf_path = LAB_BOX_PATH
        else:
            pxf_path = DEFAULT_BOX_PATH
        click.secho(f"Path set to: {pxf_path}", fg="green")

        if not pxf_path.exists():
            click.secho("[ERROR]: Box path entered does not exist", fg="red")

        success = mount_drive(str(pxf_path), str(drive_letter))

        if not is_task_registered(TASK_NAME):
            rel_path = "Projects/Pipeline/mountpxf/mountpxf.exe"
            exe_path = pxf_path / rel_path

            if persistent:
                if lab:
                    device_type = "lab"
                else:
                    device_type = "personal"
                register_task(
                    str(exe_path), device_type, TASK_NAME, drive_letter
                )

        if unpersist:
            delete_task()

        else:
            click.secho("[ERROR] Task Exists", fg="red")

        sys.exit(0 if success else 1)

    else:
        success = unmount_drive(drive_letter)
        if success:
            click.secho(
                    f"[SUCCESS]: Drive {drive_letter} unmounted",
                    fg="green"
                )
        else:
            click.secho(
                    "[ERROR]: Drive letter does not exist", fg="red"
                )
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()