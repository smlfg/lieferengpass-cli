import pytest

from helpers import (
    REPO,
    FakeServer,
    combined,
    environment,
    home_dir,
    json_object,
    run_tool,
    source_spec,
)

SUCHEN = ["suche", "--wirkstoff", "amoxicillin", "--json"]

COMMANDS = [
    pytest.param(["pruefe", "Amoxicillin"], None, id="pruefe"),
    pytest.param(["suche", "--wirkstoff", "amoxicillin"], None, id="suche"),
    pytest.param(["zeige", "1"], SUCHEN, id="zeige"),
    pytest.param(["neu", "--tage", "7"], None, id="neu"),
    pytest.param(["watch", "add", "Testmedikament"], None, id="watch-add"),
    pytest.param(
        ["watch", "list"],
        ["watch", "add", "Testmedikament", "--json"],
        id="watch-list",
    ),
    pytest.param(
        ["watch"], ["watch", "add", "Amoxicillin", "--json"], id="watch"
    ),
    pytest.param(["config"], None, id="config"),
]


@pytest.mark.parametrize("args,prepare", COMMANDS)
def test_json_vor_und_nach_dem_unterkommando(args, prepare):
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        env = environment(server, home)
        if prepare:
            prepared = run_tool(prepare, env)
            assert prepared.returncode == 0, combined(prepared)
        for command in (["--json", *args], [*args, "--json"]):
            result = run_tool(command, env)
            assert result.returncode == 0, combined(result)
            data = json_object(result)
            assert isinstance(data, dict)


def test_json_im_pty_vor_und_nach_dem_unterkommando():
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        env = environment(server, home)
        for command in (
            ["--json", "suche", "--wirkstoff", "amoxicillin"],
            ["suche", "--wirkstoff", "amoxicillin", "--json"],
        ):
            result = run_tool(command, env, tty=True)
            assert result.returncode == 0, combined(result)
            data = json_object(result)
            assert isinstance(data, dict)
