#!/usr/bin/env python3

import re
import sys
import subprocess

from pathlib import Path
from platformdirs import PlatformDirs


def strip_app_name(file_name):
    if bool(re.search("-", file_name)):
        return re.split(r"-[0-9]", file_name)[0]
    elif bool(re.search("_", file_name)):
        return re.split(r"_[0-9]", file_name)[0]
    else:
        return file_name


def executable_permission(pathfile):
    try:
        subprocess.run(["test", "-x", pathfile], check=True)
    except subprocess.CalledProcessError:
        try:
            subprocess.run(["sudo", "chmod", "+x", pathfile], check=True)
        except subprocess.CalledProcessError:
            print("Some error occured while giving executable permission to AppImage")
            sys.exit(1)
    return


def rename_file(pathfile):
    updated_file_name = strip_app_name(pathfile.stem)

    updated_file_name_with_suffix = updated_file_name + ".AppImage"

    renamed_pathfile = Path(
        pathfile.parent,
        updated_file_name_with_suffix,
    )
    pathfile = pathfile.rename(renamed_pathfile)
    return pathfile


# Need the app to have executable permission
def get_app_icon(pathfile):
    tempDir = Path(pathfile.parent, ".temp_for_icon")
    try:
        tempDir.mkdir()
        subprocess.run([pathfile, "--appimage-extract"], cwd=tempDir)

        icon_path = Path(tempDir, "squashfs-root/.DirIcon").resolve()

        dirs = PlatformDirs("AppIcons_for_AppImages")
        userDataPath = Path(dirs.user_data_dir)

        print(userDataPath)

        if not userDataPath.exists():
            userDataPath.mkdir()

        icon_path = icon_path.move(Path(userDataPath, icon_path.name))
        subprocess.run(["rm", "-rf", tempDir], capture_output=True)

        return icon_path
    except Exception as e:
        print("ERROR fetching appicon")
        print(f"Error: {e}")
        if tempDir.exists():
            subprocess.run(["rm", "-rf", tempDir], capture_output=True)
        sys.exit(1)


def create_desktop_entry(pathfile, icon_path):
    file_name = pathfile.stem
    desktop_entry_template = f"""
[Desktop Entry]
Name={file_name}
Exec={pathfile}
Icon={icon_path}
Type=Application
Categories=Utility;
Terminal=false
StartupNotify=true
"""
    dirs = PlatformDirs()
    desktopEntryPath = Path(dirs.user_data_dir, "applications", file_name + ".desktop")
    desktopEntryPath.touch()
    desktopEntryPath.write_text(desktop_entry_template)

    applicationsDir = Path(dirs.user_data_dir, "applications")
    subprocess.run(["update-desktop-database", applicationsDir])
    return desktopEntryPath


def main():
    if len(sys.argv) != 2:
        print("Usage: addIcon <path_to_app_image>")
        sys.exit(1)

    pathfile = Path(sys.argv[1])

    if not pathfile.exists() or not pathfile.is_file():
        print("File not specified or found in path")
        sys.exit(1)

    if pathfile.suffix != ".AppImage":
        print("File is not an AppImage")
        sys.exit(1)

    print("LOG: All prerequsites completed")
    pathfile = rename_file(pathfile)
    print("LOG: Updated path file")
    executable_permission(pathfile)
    print("LOG: Gave execution permission to appImage ")
    icon_path = get_app_icon(pathfile)
    print("LOG: Got App Icon")
    desktopEntryPath = create_desktop_entry(pathfile, icon_path)
    print(desktopEntryPath)


if __name__ == "__main__":
    main()
