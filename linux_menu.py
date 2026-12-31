import os
import pathlib
import re
import shlex
import shutil
import stat
import subprocess
import sys
from media_formats import VIDEO_INPUTS, AUDIO_INPUTS, AUDIO_OUTPUTS


APP_FOLDER_NAME = "UwUConverter"
APP_ICON_NAME = "uwuconverter"

SCRIPT_FOLDERS = {
    "Nautilus": pathlib.Path.home()
    / ".local/share/nautilus/scripts",
    "Nemo": pathlib.Path.home()
    / ".local/share/nemo/scripts",
    "Caja": pathlib.Path.home()
    / ".config/caja/scripts",
}

XDG_DATA_HOME = pathlib.Path(
    os.environ.get(
        "XDG_DATA_HOME",
        str(
            pathlib.Path.home()
            / ".local/share"
        ),
    )
)

DOLPHIN_FOLDER = (
    XDG_DATA_HOME
    / "kio/servicemenus"
)

# KDE Frameworks before 5.85 used kservices5. Old UwUConverter builds
# could leave service-menu files there, causing every action to appear twice
# after KDE was upgraded. Clean all user-level locations we have used.
DOLPHIN_SERVICE_FOLDERS = [
    DOLPHIN_FOLDER,
    XDG_DATA_HOME / "kservices5",
    XDG_DATA_HOME / "kservices5/ServiceMenus",
    XDG_DATA_HOME / "kservices/ServiceMenus",
    pathlib.Path.home()
    / ".kde4/share/kde4/services/ServiceMenus",
]

OLD_SCRIPT_NAMES = {
    "Batch Convert With UwUConverter",
}


# KDE/Dolphin service menus match MIME types, not filename extensions.
# Keep this intentionally simple and explicit for the formats supported
# by UwUConverter.
MIME_TYPES = {
    ".ts": "video/mp2t",
    ".mts": "video/mp2t",
    ".m2ts": "video/mp2t",
    ".flv": "video/x-flv",
    ".m4v": "video/mp4",
    ".wmv": "video/x-ms-wmv",
    ".mpg": "video/mpeg",
    ".mpeg": "video/mpeg",
    ".3gp": "video/3gpp",
    ".vob": "video/mpeg",
    ".ogv": "video/ogg",
    ".aiff": "audio/x-aiff",
    ".aif": "audio/x-aiff",
    ".m4a": "audio/mp4",
    ".m4b": "audio/mp4",
    ".mka": "audio/x-matroska",
    ".aac": "audio/aac",
    ".ac3": "audio/ac3",
    ".wma": "audio/x-ms-wma",
    ".mp2": "audio/mp2",
    ".oga": "audio/ogg",
    ".ape": "audio/x-ape",
    ".wv": "audio/x-wavpack",
    ".caf": "audio/x-caf",
    ".au": "audio/basic",
    ".mp4": "video/mp4",
    ".mkv": "video/x-matroska",
    ".mov": "video/quicktime",
    ".avi": "video/x-msvideo",
    ".webm": "video/webm",

    ".mp3": "audio/mpeg",
    ".wav": "audio/x-wav",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
    ".opus": "audio/ogg",

    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".raw": "image/x-dcraw",

    ".pdf": "application/pdf",
    ".docx": (
        "application/vnd.openxmlformats-officedocument."
        "wordprocessingml.document"
    ),
    ".odt": "application/vnd.oasis.opendocument.text",
    ".txt": "text/plain",

    ".xlsx": (
        "application/vnd.openxmlformats-officedocument."
        "spreadsheetml.sheet"
    ),
    ".xls": "application/vnd.ms-excel",
    ".xlsb": "application/vnd.ms-excel.sheet.binary.macroEnabled.12",
    ".xlsm": "application/vnd.ms-excel.sheet.macroEnabled.12",
    ".ods": "application/vnd.oasis.opendocument.spreadsheet",
    ".csv": "text/csv",
    ".tsv": "text/tab-separated-values",

    ".obj": "model/obj",
    ".stl": "model/stl",
    ".ply": "application/x-ply",
    ".glb": "model/gltf-binary",
}




DOLPHIN_FILE_CATEGORIES = {
    "video": sorted(VIDEO_INPUTS),
    "audio": sorted(AUDIO_INPUTS),
    "image": [
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".ico",
        ".tif",
        ".tiff",
        ".raw",
    ],
    "document": [
        ".pdf",
        ".docx",
        ".odt",
        ".txt",
    ],
    "spreadsheet": [
        ".xlsx",
        ".xls",
        ".xlsb",
        ".xlsm",
        ".ods",
        ".csv",
        ".tsv",
    ],
    "model": [
        ".obj",
        ".stl",
        ".ply",
        ".glb",
    ],
}


ARCHIVE_MIME_TYPES = [
    "application/x-7z-compressed",
    "application/zip",
    "application/vnd.rar",
    "application/x-rar",
    "application/x-tar",
    "application/gzip",
    "application/x-gzip",
    "application/x-bzip2",
    "application/x-xz",
    "application/x-lzma",
    "application/vnd.ms-cab-compressed",
    "application/x-iso9660-image",
    "application/x-arj",
    "application/x-lzh-compressed",
    "application/x-xar",
]

def CreateExtensions(file_types):
    from settings import filter_file_types, enabled
    file_types = filter_file_types(file_types)
    cleanup_linux_integrations()

    # Nautilus/Nemo/Caja currently get the folder batch launcher.
    for manager, root in SCRIPT_FOLDERS.items():
        app_folder = root / APP_FOLDER_NAME
        app_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        launcher = app_folder / (
            "Batch Convert With UwUConverter"
        )

        if enabled("batch"):
            launcher.write_text(
                build_folder_gui_script(),
                encoding="utf-8"
            )
            make_executable(launcher)

        zip_launcher = app_folder / (
            "Compress Selection to ZIP With UwUConverter"
        )

        if enabled("archive"):
            zip_launcher.write_text(
                build_zip_selection_script(),
                encoding="utf-8"
            )
            make_executable(zip_launcher)

        archive_launcher = app_folder / (
            "Open Archive in UwUConverter"
        )

        if enabled("archive"):
            archive_launcher.write_text(
                build_archive_open_script(),
                encoding="utf-8"
            )
            make_executable(archive_launcher)

        pdf_launcher = app_folder / (
            "Combine Selected Images into One PDF With UwUConverter"
        )

        if enabled("image"):
            pdf_launcher.write_text(
                build_images_to_pdf_script(),
                encoding="utf-8"
            )
            make_executable(
                pdf_launcher
            )

        print(
            f"Installed {manager} batch GUI launcher: "
            f"{launcher}"
        )

    if enabled("batch"):
        create_dolphin_batch_gui_menu()
    create_dolphin_file_menus(file_types)

    if enabled("image"):
        create_dolphin_images_to_pdf_menu()

    if enabled("archive"):
        create_dolphin_archive_menu()
        create_dolphin_zip_selection_menu()

    refresh_kde_service_cache()

    print(
        "Installed Dolphin UwUConverter menus: "
        + str(DOLPHIN_FOLDER)
    )


def RemoveExtensions(file_types=None):
    removed = cleanup_linux_integrations()
    refresh_kde_service_cache()

    if removed:
        print(
            "Removed UwUConverter Linux integrations:"
        )

        for path in removed:
            print(path)
    else:
        print(
            "No UwUConverter Linux integrations were found."
        )


def _discover_user_dolphin_service_folders():
    folders = list(
        DOLPHIN_SERVICE_FOLDERS
    )
    home = pathlib.Path.home().resolve()

    for command_name in (
        "qtpaths6",
        "qtpaths",
        "qtpaths-qt6",
    ):
        executable = shutil.which(
            command_name
        )

        if not executable:
            continue

        try:
            result = subprocess.run(
                [
                    executable,
                    "--locate-dirs",
                    "GenericDataLocation",
                    "kio/servicemenus",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=4,
                check=False,
            )
        except (
            OSError,
            subprocess.TimeoutExpired,
        ):
            continue

        if result.returncode != 0:
            continue

        for raw_path in result.stdout.strip().split(
            os.pathsep
        ):
            if not raw_path:
                continue

            candidate = pathlib.Path(
                raw_path
            ).expanduser()

            try:
                resolved = candidate.resolve()
                resolved.relative_to(
                    home
                )
            except (
                OSError,
                ValueError,
            ):
                # Never remove system-wide service menus from a user install.
                continue

            if resolved not in folders:
                folders.append(
                    resolved
                )

        break

    return folders


def _is_uwu_service_menu(path):
    if "uwuconverter" in path.name.casefold():
        return True

    try:
        content = path.read_text(
            encoding="utf-8",
            errors="ignore",
        )
    except OSError:
        return False

    return "uwuconverter" in content.casefold()


def cleanup_linux_integrations():
    removed = []

    for root in SCRIPT_FOLDERS.values():
        app_folder = root / APP_FOLDER_NAME

        if app_folder.exists():
            shutil.rmtree(app_folder)
            removed.append(str(app_folder))

        for old_name in OLD_SCRIPT_NAMES:
            old_path = root / old_name

            if old_path.exists():
                if old_path.is_dir():
                    shutil.rmtree(old_path)
                else:
                    old_path.unlink()

                removed.append(str(old_path))

    # Remove every user-level service menu that belongs to UwUConverter,
    # including the old universal menu and legacy files whose filename did not
    # follow the current uwuconverter-*.desktop naming convention.
    for service_folder in _discover_user_dolphin_service_folders():
        if not service_folder.exists():
            continue

        for path in service_folder.glob("*.desktop"):
            if not _is_uwu_service_menu(path):
                continue

            if path.is_file() or path.is_symlink():
                try:
                    path.unlink()
                except OSError:
                    continue

                removed.append(
                    str(path)
                )

    return removed


def refresh_kde_service_cache():
    for executable_name in (
        "kbuildsycoca6",
        "kbuildsycoca5",
    ):
        executable = shutil.which(
            executable_name
        )

        if not executable:
            continue

        try:
            result = subprocess.run(
                [
                    executable,
                    "--noincremental",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
                check=False,
            )

            if result.returncode != 0:
                subprocess.run(
                    [executable],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=15,
                    check=False,
                )
        except (
            OSError,
            subprocess.TimeoutExpired,
        ):
            pass

        return


def create_dolphin_batch_gui_menu():
    DOLPHIN_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    path = (
        DOLPHIN_FOLDER
        / "uwuconverter-batch-gui.desktop"
    )

    command = " ".join(
        shlex.quote(part)
        for part in batch_gui_command()
    )

    content = "\n".join(
        [
            "[Desktop Entry]",
            "Type=Service",
            "Icon=" + APP_ICON_NAME,
            "MimeType=inode/directory;",
            "X-KDE-Protocols=file",
            "Actions=uwuBatchGui;",
            "X-KDE-Priority=TopLevel",
            "",
            "[Desktop Action uwuBatchGui]",
            "Name=Batch Convert With UwUConverter",
            "Icon=" + APP_ICON_NAME,
            "Exec=" + command + " %f",
            "",
        ]
    )

    path.write_text(
        content,
        encoding="utf-8"
    )

    make_executable(path)


def _mime_slug(mime_type):
    return re.sub(
        r"[^a-z0-9]+",
        "-",
        mime_type.casefold(),
    ).strip("-")


def _actions_for_extension(
    file_types,
    extension,
):
    result = []
    seen = set()

    for label, action in flatten_conversions(
        file_types.get(
            extension,
            [],
        )
    ):
        action_key = str(
            action
        ).casefold()

        if action_key in seen:
            continue

        seen.add(
            action_key
        )
        result.append(
            (
                label,
                action,
            )
        )

    return result


def create_dolphin_file_menus(file_types):
    DOLPHIN_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    # A universal menu makes Dolphin show actions that are invalid for the
    # clicked file. Generate one menu per MIME type instead. When multiple
    # extensions share one MIME type (for example .jpg and .jpeg), expose only
    # the intersection of actions that are valid for every such extension.
    mime_extensions = {}

    for extension in file_types:
        mime_type = MIME_TYPES.get(
            extension
        )

        if not mime_type:
            continue

        mime_extensions.setdefault(
            mime_type,
            [],
        ).append(
            extension
        )

    for mime_type, extensions in sorted(
        mime_extensions.items()
    ):
        action_lists = [
            _actions_for_extension(
                file_types,
                extension,
            )
            for extension in extensions
        ]

        if not action_lists:
            continue

        common_actions = {
            str(action).casefold()
            for _, action in action_lists[0]
        }

        for action_list in action_lists[1:]:
            common_actions.intersection_update(
                str(action).casefold()
                for _, action in action_list
            )

        actions = [
            (
                label,
                action,
            )
            for label, action in action_lists[0]
            if str(action).casefold()
            in common_actions
        ]

        groups = {}
        for label, action in actions:
            if action.startswith(("VIDEO_COMPRESS_", "IMAGE_COMPRESS_")):
                group = ("-compress", "UwUConverter — Compress")
            elif mime_type.startswith("video/") and action.lower() in AUDIO_OUTPUTS:
                group = ("-audio", "UwUConverter — Extract Audio")
            elif mime_type.startswith("video/"):
                group = ("", "UwUConverter — Convert Video")
            elif mime_type.startswith("image/"):
                group = ("", "UwUConverter — Convert Image")
            else:
                group = ("", "Convert With UwUConverter ^-^")
            groups.setdefault(group, []).append((label.rsplit(" - ", 1)[-1], action))

        for (suffix, title), entries in groups.items():
            _write_dolphin_menu(mime_type, suffix, title, entries)


def _write_dolphin_menu(mime_type, suffix, title, entries):
    path = DOLPHIN_FOLDER / f"uwuconverter-mime-{_mime_slug(mime_type)}{suffix}.desktop"
    ids = [f"uwu_{action.lower()}" for _, action in entries]
    lines = [
        "[Desktop Entry]",
        "Type=Service",
        "Icon=" + APP_ICON_NAME,
        f"MimeType={mime_type};",
        "X-KDE-Protocols=file",
        "Actions=" + ";".join(ids) + ";",
        "X-KDE-Submenu=" + title,
        "X-KDE-Priority=TopLevel",
        "",
    ]
    for action_id, (label, action) in zip(ids, entries):
        command = shlex.join(multi_file_command(action))
        lines.extend([
            f"[Desktop Action {action_id}]",
            "Name=" + label,
            "Icon=" + APP_ICON_NAME,
            "Exec=" + command + " %F",
            "",
        ])
    path.write_text("\n".join(lines), encoding="utf-8")
    make_executable(path)


def create_dolphin_images_to_pdf_menu():
    DOLPHIN_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    image_mime_types = []

    for extension in DOLPHIN_FILE_CATEGORIES[
        "image"
    ]:
        mime_type = MIME_TYPES.get(
            extension
        )

        if (
            mime_type
            and mime_type not in image_mime_types
        ):
            image_mime_types.append(
                mime_type
            )

    command = " ".join(
        shlex.quote(part)
        for part in multi_file_command(
            "IMAGES_TO_SINGLE_PDF"
        )
    )

    path = (
        DOLPHIN_FOLDER
        / "uwuconverter-images-to-pdf.desktop"
    )

    content = "\n".join(
        [
            "[Desktop Entry]",
            "Type=Service",
            "Icon=" + APP_ICON_NAME,
            "MimeType="
            + ";".join(
                image_mime_types
            )
            + ";",
            "X-KDE-Protocols=file",
            "Actions=uwuImagesToPdf;",
            "X-KDE-MinNumberOfUrls=2",
            "X-KDE-Priority=TopLevel",
            "",
            "[Desktop Action uwuImagesToPdf]",
            "Name=Combine Selected Images into One PDF With UwUConverter",
            "Icon=" + APP_ICON_NAME,
            "Exec=" + command + " %F",
            "",
        ]
    )

    path.write_text(
        content,
        encoding="utf-8"
    )

    make_executable(
        path
    )



def create_dolphin_zip_selection_menu():
    DOLPHIN_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    path = (
        DOLPHIN_FOLDER
        / "uwuconverter-compress-selection-zip.desktop"
    )

    command = " ".join(
        shlex.quote(part)
        for part in multi_file_command(
            "ARCHIVE_CREATE_ZIP_PROMPT"
        )
    )

    content = "\n".join(
        [
            "[Desktop Entry]",
            "Type=Service",
            "Icon=" + APP_ICON_NAME,
            "MimeType=application/octet-stream;inode/directory;",
            "X-KDE-Protocols=file",
            "Actions=uwuCompressSelectionZip;",
            "X-KDE-Priority=TopLevel",
            "",
            "[Desktop Action uwuCompressSelectionZip]",
            "Name=Compress Selection to ZIP With UwUConverter",
            "Icon=" + APP_ICON_NAME,
            "Exec=" + command + " %F",
            "",
        ]
    )

    path.write_text(
        content,
        encoding="utf-8"
    )

    make_executable(
        path
    )


def create_dolphin_archive_menu():
    DOLPHIN_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    path = (
        DOLPHIN_FOLDER
        / "uwuconverter-archive-extract.desktop"
    )

    mime_line = ";".join(
        ARCHIVE_MIME_TYPES
    ) + ";"

    actions = [
        (
            "uwuArchiveOpen",
            "Open Archive Manager",
            "ARCHIVE_OPEN_UI",
        ),
        (
            "uwuExtractHere",
            "Extract Here",
            "ARCHIVE_EXTRACT_HERE",
        ),
        (
            "uwuExtractFolder",
            "Extract to Archive-Named Folder",
            "ARCHIVE_EXTRACT_FOLDER",
        ),
        (
            "uwuExtractHereDelete",
            "Extract Here and Delete Archive",
            "ARCHIVE_EXTRACT_HERE_DELETE",
        ),
        (
            "uwuExtractFolderDelete",
            "Extract to Archive-Named Folder and Delete Archive",
            "ARCHIVE_EXTRACT_FOLDER_DELETE",
        ),
    ]

    lines = [
        "[Desktop Entry]",
        "Type=Service",
        "Icon=" + APP_ICON_NAME,
        "MimeType=" + mime_line,
        "X-KDE-Protocols=file",
        "Actions="
        + ";".join(
            action_id
            for action_id, _, _ in actions
        )
        + ";",
        "X-KDE-Submenu="
        "Archive With UwUConverter ^-^",
        "X-KDE-Priority=TopLevel",
        "",
    ]

    for action_id, label, action in actions:
        command = " ".join(
            shlex.quote(part)
            for part in multi_file_command(
                action
            )
        )

        lines.extend(
            [
                f"[Desktop Action {action_id}]",
                "Name=" + label,
                "Icon=" + APP_ICON_NAME,
                "Exec=" + command + " %F",
                "",
            ]
        )

    path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    make_executable(path)



def archive_cli_command(arguments):
    if getattr(sys, "frozen", False):
        installed_cli = (
            pathlib.Path.home()
            / ".local/bin/UwUConverter"
        )

        if installed_cli.is_file():
            return [
                str(installed_cli),
                *arguments,
            ]

        executable_folder = pathlib.Path(
            sys.executable
        ).resolve().parent

        for name in (
            "UwUConverterCLI",
            "UwUConverter",
        ):
            candidate = executable_folder / name

            if (
                candidate.is_file()
                and candidate.resolve()
                != pathlib.Path(
                    sys.executable
                ).resolve()
            ):
                return [
                    str(candidate),
                    *arguments,
                ]

        raise FileNotFoundError(
            "UwUConverter CLI was not found. "
            "Install the CLI before creating archive menus."
        )

    cli_script = (
        pathlib.Path(__file__)
        .resolve()
        .parent
        / "cli.py"
    )

    return [
        sys.executable,
        str(cli_script),
        *arguments,
    ]


def flatten_conversions(items, prefix=""):
    result = []

    for _, label, action in items:
        if isinstance(action, list):
            nested_prefix = (
                label
                if not prefix
                else prefix + " - " + label
            )

            result.extend(
                flatten_conversions(
                    action,
                    nested_prefix
                )
            )
            continue

        display_label = (
            label
            if not prefix
            else prefix + " - " + label
        )

        result.append(
            (
                display_label,
                action
            )
        )

    return result


def multi_file_command(convert_type):
    if getattr(sys, "frozen", False):
        return [
            sys.executable,
            "__MULTI__",
            convert_type,
        ]

    converter = (
        pathlib.Path(__file__)
        .resolve()
        .parent
        / "Converter.py"
    )

    return [
        sys.executable,
        str(converter),
        "__MULTI__",
        convert_type,
    ]



def build_archive_open_script():
    command = " ".join(
        shlex.quote(part)
        for part in multi_file_command(
            "ARCHIVE_OPEN_UI"
        )
    )

    return (
        "#!/usr/bin/env bash\n"
        "set -u\n"
        "paths=()\n"
        "\n"
        "if [ \"$#\" -gt 0 ]; then\n"
        "    paths=(\"$@\")\n"
        "else\n"
        "    selected=\"${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    if [ -z \"$selected\" ]; then\n"
        "        selected=\"${NEMO_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    fi\n"
        "    if [ -z \"$selected\" ]; then\n"
        "        selected=\"${CAJA_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    fi\n"
        "\n"
        "    while IFS= read -r selected_path; do\n"
        "        if [ -n \"$selected_path\" ]; then\n"
        "            paths+=(\"$selected_path\")\n"
        "        fi\n"
        "    done <<< \"$selected\"\n"
        "fi\n"
        "\n"
        "if [ \"${#paths[@]}\" -gt 0 ]; then\n"
        f"    {command} \"${{paths[0]}}\" "
        ">/dev/null 2>&1 &\n"
        "fi\n"
    )


def build_images_to_pdf_script():
    command = " ".join(
        shlex.quote(part)
        for part in multi_file_command(
            "IMAGES_TO_SINGLE_PDF"
        )
    )

    return (
        "#!/usr/bin/env bash\n"
        "set -u\n"
        "paths=()\n"
        "\n"
        "if [ \"$#\" -gt 0 ]; then\n"
        "    paths=(\"$@\")\n"
        "else\n"
        "    selected=\"${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    if [ -z \"$selected\" ]; then\n"
        "        selected=\"${NEMO_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    fi\n"
        "    if [ -z \"$selected\" ]; then\n"
        "        selected=\"${CAJA_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    fi\n"
        "\n"
        "    while IFS= read -r selected_path; do\n"
        "        if [ -n \"$selected_path\" ]; then\n"
        "            paths+=(\"$selected_path\")\n"
        "        fi\n"
        "    done <<< \"$selected\"\n"
        "fi\n"
        "\n"
        "if [ \"${#paths[@]}\" -ge 2 ]; then\n"
        f"    {command} \"${{paths[@]}}\" "
        ">/dev/null 2>&1 &\n"
        "fi\n"
    )


def build_zip_selection_script():
    command = " ".join(
        shlex.quote(part)
        for part in multi_file_command(
            "ARCHIVE_CREATE_ZIP_PROMPT"
        )
    )

    return (
        "#!/usr/bin/env bash\n"
        "set -u\n"
        "paths=()\n"
        "\n"
        "if [ \"$#\" -gt 0 ]; then\n"
        "    paths=(\"$@\")\n"
        "else\n"
        "    selected=\"${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    if [ -z \"$selected\" ]; then\n"
        "        selected=\"${NEMO_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    fi\n"
        "    if [ -z \"$selected\" ]; then\n"
        "        selected=\"${CAJA_SCRIPT_SELECTED_FILE_PATHS:-}\"\n"
        "    fi\n"
        "\n"
        "    while IFS= read -r selected_path; do\n"
        "        if [ -n \"$selected_path\" ]; then\n"
        "            paths+=(\"$selected_path\")\n"
        "        fi\n"
        "    done <<< \"$selected\"\n"
        "fi\n"
        "\n"
        "if [ \"${#paths[@]}\" -gt 0 ]; then\n"
        f"    {command} \"${{paths[@]}}\" "
        ">/dev/null 2>&1 &\n"
        "fi\n"
    )


def build_folder_gui_script():
    command = " ".join(
        shlex.quote(part)
        for part in batch_gui_command()
    )

    return (
        "#!/usr/bin/env bash\n"
        "set -u\n"
        "for folder_path in \"$@\"; do\n"
        "    if [ -d \"$folder_path\" ]; then\n"
        f"        {command} \"$folder_path\" "
        ">/dev/null 2>&1 &\n"
        "    fi\n"
        "done\n"
    )


def batch_gui_command():
    if getattr(sys, "frozen", False):
        return [
            sys.executable,
            "__BATCH_GUI__",
        ]

    converter = (
        pathlib.Path(__file__)
        .resolve()
        .parent
        / "Converter.py"
    )

    return [
        sys.executable,
        str(converter),
        "__BATCH_GUI__",
    ]


def make_executable(path):
    path.chmod(
        path.stat().st_mode
        | stat.S_IXUSR
        | stat.S_IXGRP
        | stat.S_IXOTH
    )
