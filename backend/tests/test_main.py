import pytest

from poketower import main


def test_main_prints_greeting(capsys: pytest.CaptureFixture[str]) -> None:
    # Arrange
    expected_output = "Hello from poketower!\n"

    # Act
    main()

    # Assert
    assert capsys.readouterr().out == expected_output
