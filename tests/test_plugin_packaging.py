import json
import re
import unittest
from pathlib import Path

from issue_delivery_orchestrator import __version__


ROOT = Path(__file__).resolve().parents[1]


class PluginPackagingTests(unittest.TestCase):
    def test_codex_and_claude_manifests_share_identity_and_version(self):
        codex = json.loads((ROOT / ".codex-plugin" / "plugin.json").read_text())
        claude = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        package = json.loads((ROOT / "package.json").read_text())
        project = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M)

        self.assertEqual(claude["name"], codex["name"])
        self.assertEqual(
            {codex["version"], claude["version"], package["version"], project.group(1)},
            {__version__},
        )

    def test_skills_name_siblings_without_codex_invocation_syntax(self):
        for path in (ROOT / "skills").rglob("*.md"):
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertNotRegex(path.read_text(), r"\$(issue-delivery-|linear-local)")

    def test_pre_approved_spec_contract_is_linked_and_names_its_signals(self):
        orchestrator = (ROOT / "skills" / "issue-delivery-orchestrator" / "SKILL.md").read_text()
        contract = (
            ROOT / "skills" / "issue-delivery-orchestrator" / "references" / "pre-approved-spec.md"
        ).read_text()

        self.assertIn("references/pre-approved-spec.md", orchestrator)
        for signal in (
            "codex-linear issue spec-approval <issue> --prefix <prefix>",
            "Prototipo: aprobado",
            "Prototipo: no (<motivo>)",
            "prototype-adopt",
            "## Prototipo aprobado",
        ):
            self.assertIn(signal, contract)

    def test_grill_requires_change_diagrams_with_a_rendering_guide(self):
        grill = (ROOT / "skills" / "issue-delivery-grill" / "SKILL.md").read_text()
        guide = (ROOT / "skills" / "issue-delivery-grill" / "references" / "change-diagrams.md").read_text()

        self.assertIn("## Change Diagrams", grill)
        self.assertLess(grill.index("## Solution\n"), grill.index("## Change Diagrams\n"))
        self.assertIn("references/change-diagrams.md", grill)
        for signal in ("flowchart TB", "flowchart LR", "erDiagram", "classDef cambia",
                       "render-diagram.mjs", "codex-linear file upload"):
            self.assertIn(signal, guide)
        scripts = ROOT / "skills" / "issue-delivery-grill" / "scripts"
        self.assertIn("Leyenda", (scripts / "render-diagram.mjs").read_text())
        self.assertEqual("base", json.loads((scripts / "mermaid-config.json").read_text())["theme"])

    def test_runs_implement_and_verify_the_approved_change_diagrams(self):
        implement = (ROOT / "skills" / "issue-delivery-implement" / "SKILL.md").read_text()
        refactor = (ROOT / "skills" / "issue-delivery-orchestrator" / "references" / "refactor-review.md").read_text()
        orchestrator = (ROOT / "skills" / "issue-delivery-orchestrator" / "SKILL.md").read_text()

        self.assertIn("`Change Diagrams` aprobada como requisito", implement)
        self.assertIn("## Gate de conformidad con los diagramas aprobados", refactor)
        self.assertLess(refactor.index("## Gate de conformidad arquitectónica"),
                        refactor.index("## Gate de conformidad con los diagramas aprobados"))
        self.assertIn("la fuente Mermaid de `Change Diagrams`", orchestrator)

    def test_request_review_marks_the_conductor_workspace(self):
        orchestrator = (ROOT / "skills" / "issue-delivery-orchestrator" / "SKILL.md").read_text()
        section = orchestrator[orchestrator.index("## Pedir review"):orchestrator.index("## Review humano posterior")]

        self.assertIn('--name "[R] <nombre actual>"', section)
        self.assertIn("si todavía no empieza con `[R] `", section)

    def test_pm_channel_routes_user_questions_to_the_pm_session(self):
        references = ROOT / "skills" / "issue-delivery-orchestrator" / "references"
        channel = (references / "pm-channel.md").read_text()
        orchestrator = (ROOT / "skills" / "issue-delivery-orchestrator" / "SKILL.md").read_text()
        policy = (references / "decision-policy.md").read_text()

        self.assertIn('Canal del PM: sesión "Supervisor <ISSUE>" de este workspace', channel)
        self.assertIn("Canal del PM: workspace <workspaceId>", channel)
        self.assertIn("Pregunta del run IDO <ISSUE> (sesión <$CONDUCTOR_SESSION_ID>):", channel)
        self.assertIn("Aviso del run IDO <ISSUE>:", channel)
        self.assertIn("`<nombre del workspace> · Runs`", channel)
        self.assertIn("conductor message create --session", channel)
        self.assertIn("[pm-channel.md](references/pm-channel.md)", orchestrator)
        self.assertIn("[pm-channel.md](pm-channel.md)", policy)

    def test_repository_rules_win_over_silent_specs_and_prototypes(self):
        skills = ROOT / "skills"
        references = skills / "issue-delivery-orchestrator" / "references"
        policy = (references / "decision-policy.md").read_text()
        triage = (skills / "issue-delivery-blocker-triage" / "SKILL.md").read_text()
        prototype = (references / "prototype.md").read_text()

        self.assertIn("## Cuando el spec y una regla no coinciden", policy)
        self.assertIn("sólo la omite, no hay contradicción: decidir `FIX`", triage)
        build = prototype[prototype.index("## Construirlo barato"):prototype.index("## Mostrarlo e iterar")]
        self.assertIn("`REVIEW.md`", build)
        self.assertIn("## Las reglas ganan sobre el spec", (references / "repo-rules.md").read_text())
        self.assertIn("Repository rules win over the spec",
                      (skills / "issue-delivery-grill" / "SKILL.md").read_text())

    def test_ui_reviewers_look_for_visual_defects_beyond_the_prototype(self):
        for name in ("issue-delivery-playwright-review", "issue-delivery-browser-review"):
            reviewer = (ROOT / "skills" / name / "SKILL.md").read_text()
            self.assertIn("El prototipo no cubre los errores\nvisuales de la app real", reviewer)
            self.assertIn("`decisions.md` registra por cumplir una regla", reviewer)


if __name__ == "__main__":
    unittest.main()
