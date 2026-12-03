import asyncio

import pytest
from nicegui import ElementFilter, events, ui
from nicegui.elements.mixins.disableable_element import DisableableElement
from nicegui.testing import User, UserInteraction

pytestmark = pytest.mark.asyncio(loop_scope="function")
"""Sets the default asyncio loop scope."""


async def wait_until_enabled(element: DisableableElement) -> None:
    """Utility fixture to wait until a given element is enabled.

    This should only be used along with `asyncio.wait_for`.
    """
    while not element.enabled:  # noqa: ASYNC110
        await asyncio.sleep(0.1)


async def test_labelmaker_dialog(user: User) -> None:
    """Tests the label maker dialog by opening, interacting the custom elements,
    and adding a custom label to the list.
    """
    await user.open("/")
    await user.should_see("LabelMaker Dialog")

    # Click the button and ensure the dialog opens with the correct contents
    user.find(kind=ui.button, marker="labelmaker").click()
    await user.should_see("Testing Label Constructor")
    await user.should_see("Submit")

    # Click to open the select dropdowns and ensure the options are visible
    user.find(kind=ui.select, marker="input_1").click()
    await user.should_see("OPTION_B", retries=50)
    user.find("OPTION_B").click()

    user.find(kind=ui.select, marker="input_2").click()
    await user.should_see("Option C", retries=50)
    user.find("Option C").click()

    user.find(kind=ui.select, marker="input_3").click()
    await user.should_see("Option X", retries=50)
    user.find("Option X").click()

    user.find(kind=ui.input, marker="input_0").type("abcd").trigger("keydown.tab")
    await user.should_see("abcd", retries=50)
    await user.should_not_see("Input must not be empty", retries=50)

    # The element bindings are not instantaneous, so we give it a moment to update
    add_button = user.find(kind=ui.button, marker="add").elements.pop()
    await asyncio.wait_for(wait_until_enabled(add_button), timeout=5)
    assert add_button.enabled is True

    user.find(kind=ui.button, marker="add").click()
    await user.should_see(
        kind=ui.chip, content="abcd : OPTION_B : Option C : Option X", retries=50
    )


async def test_labelmaker_dialog_remove_item(user: User) -> None:
    """Tests the label maker dialog by opening and removing an item from the custom
    list of labels.
    """
    await user.open("/")
    await user.should_see("LabelMaker Dialog")

    # Click the button and ensure the dialog opens with the correct contents
    user.find(kind=ui.button, marker="labelmaker").click()
    await user.should_see("Testing Label Constructor")
    await user.should_see("Submit")

    # Remove one of the default labels
    with user:
        for item in ElementFilter(kind=ui.icon, marker="delete").within(
            marker="label_1"
        ):
            UserInteraction(user, {item}, target=None).click()

    await user.should_not_see("1 : 2 : 3 : 4", retries=50)


async def wait_until_disabled(element: DisableableElement) -> None:
    """Utility fixture to wait until a given element is disabled.

    This should only be used along with `asyncio.wait_for`.
    """
    while element.enabled:  # noqa: ASYNC110
        await asyncio.sleep(0.1)


def clear_input(user: User, element: ui.input) -> None:
    """Simulate the browser clearing an input with its "clearable" button.

    Quasar sends `null` as the new model value. `UserInteraction.trigger` replaces
    `None` arguments with `{}`, so the listeners are called directly instead. The
    element turns the `null` into its own empty value, which is `None` before
    NiceGUI 4.0 and `""` since.
    """
    assert user.client is not None
    event_type = f"update:{element.VALUE_PROP}"
    with user.client:
        for listener in element._event_listeners.values():
            if listener.type == event_type:
                events.handle_event(
                    listener.handler,
                    events.GenericEventArguments(
                        sender=element, client=user.client, args=None
                    ),
                )


async def test_labelmaker_dialog_cleared_input(user: User) -> None:
    """Tests that a text input cleared in the browser counts as empty, whatever
    empty value the installed NiceGUI version gives it.

    The example dialog gives its first input a validator of its own as well as
    the default validator, so both must accept the cleared value.
    """
    await user.open("/")
    await user.should_see("LabelMaker Dialog")
    user.find(kind=ui.button, marker="labelmaker").click()
    await user.should_see("Testing Label Constructor")

    # Fill every input so that the add button is enabled
    for marker, option in (
        ("input_1", "OPTION_B"),
        ("input_2", "Option C"),
        ("input_3", "Option X"),
    ):
        user.find(kind=ui.select, marker=marker).click()
        await user.should_see(option, retries=50)
        user.find(option).click()

    text_input = user.find(kind=ui.input, marker="input_0").elements.pop()
    user.find(kind=ui.input, marker="input_0").type("abcd")
    add_button = user.find(kind=ui.button, marker="add").elements.pop()
    await asyncio.wait_for(wait_until_enabled(add_button), timeout=5)

    clear_input(user, text_input)

    assert not text_input.value
    await asyncio.wait_for(wait_until_disabled(add_button), timeout=5)
    assert text_input.error == "Input must not be empty"
