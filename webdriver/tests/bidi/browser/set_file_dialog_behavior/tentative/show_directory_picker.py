from pathlib import Path
import pytest

from tests.bidi import remote_mapping_to_dict
from tests.bidi.input.file_dialog_opened import assert_file_dialog_opened_event
from webdriver.bidi.undefined import UNDEFINED

pytestmark = pytest.mark.asyncio

FILE_DIALOG_OPENED_EVENT = "input.fileDialogOpened"


async def test_show_directory_picker_accept(
    bidi_session,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
    new_tab,
    temp_files,
    run_picker_script,
):
    await subscribe_events(events=[FILE_DIALOG_OPENED_EVENT])
    on_opened = wait_for_event(FILE_DIALOG_OPENED_EVENT)

    await bidi_session.browser.set_file_dialog_behavior(
        file_dialog_behavior={
            "type": "accept",
            "paths": [temp_files["subdir"]],
        }
    )

    result = await run_picker_script(
        new_tab,
        """async () => {
            const dir = await window.showDirectoryPicker();
            const readPermission = await dir.queryPermission({ mode: "read" });
            const names = [];
            for await (const [name] of dir.entries()) {
                names.push(name);
            }
            return { readPermission, names: names.sort() };
        }""",
    )

    event = await wait_for_future_safe(on_opened)
    assert_file_dialog_opened_event(
        event,
        new_tab["context"],
        "default",
        multiple=False,
        element=UNDEFINED,
    )

    parsed = remote_mapping_to_dict(result)
    assert parsed["readPermission"] == "granted"
    assert [item["value"] for item in parsed["names"]] == ["nested.txt"]


async def test_show_directory_picker_accept_readwrite(
    bidi_session,
    new_tab,
    temp_files,
    run_picker_script,
):
    await bidi_session.browser.set_file_dialog_behavior(
        file_dialog_behavior={
            "type": "accept",
            "paths": [temp_files["subdir"]],
        }
    )

    result = await run_picker_script(
        new_tab,
        """async () => {
            const dir = await window.showDirectoryPicker({ mode: "readwrite" });
            const readPermission = await dir.queryPermission({ mode: "read" });
            const writePermission = await dir.queryPermission({ mode: "readwrite" });
            const fileHandle = await dir.getFileHandle(
                "created_by_dir_picker.txt",
                { create: true },
            );
            const writable = await fileHandle.createWritable();
            await writable.write("Written via BiDi");
            await writable.close();
            return { readPermission, writePermission };
        }""",
    )

    assert remote_mapping_to_dict(result) == {
        "readPermission": "granted",
        "writePermission": "granted",
    }
    created_path = Path(temp_files["subdir"]) / "created_by_dir_picker.txt"
    assert created_path.read_text(encoding="utf-8") == "Written via BiDi"


async def test_show_directory_picker_dismiss(
    bidi_session, new_tab, get_picker_error
):
    await bidi_session.browser.set_file_dialog_behavior(
        file_dialog_behavior={"type": "dismiss"}
    )

    assert await get_picker_error(new_tab, "showDirectoryPicker") == "AbortError"


@pytest.mark.parametrize(
    "case", ["file", "multiple_directories", "nonexistent"]
)
async def test_show_directory_picker_unselectable_paths(
    bidi_session, new_tab, temp_files, get_picker_error, case
):
    paths_by_case = {
        "file": [temp_files["file1"]],
        "multiple_directories": [temp_files["subdir"], temp_files["subdir2"]],
        "nonexistent": [str(Path(temp_files["root"]) / "missing_dir")],
    }
    await bidi_session.browser.set_file_dialog_behavior(
        file_dialog_behavior={
            "type": "accept",
            "paths": paths_by_case[case],
        }
    )

    assert await get_picker_error(new_tab, "showDirectoryPicker") == "AbortError"
