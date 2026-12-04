"""BSA276 autonomous no-unnecessary-pauses source-bound acceptance controller.

No synthetic test pretends to sign an original textbook science proof:
math and owner-provenance tests are separate; here mocked finite gates test
restart behavior, ordered dispatch, CI lock, and mandatory continuation.
"""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import sys
import types

# This snapshot may lack the declared schema dependency; this synthetic flow
# mocks the owner gate and never runs visual validation.
try:
    import jsonschema  # noqa: F401
except ModuleNotFoundError:
    stub=types.ModuleType("jsonschema")
    stub.Draft202012Validator=type("ImportOnlyValidator",(),{})
    stub.FormatChecker=type("ImportOnlyFormatChecker",(),{})
    sys.modules["jsonschema"]=stub

from app_generator.runtime import v3_autonomous_academic_advancement as auto

HEAD="a"*40
PROPOSAL="b"*64


class AutonomousAcademicFlow(TestCase):
    def case(self,previous_head=False,failed_ci=False,
             auto_run=None,max_steps=24,raise_a3=False):
        with TemporaryDirectory() as temp:
            private=Path(temp)
            root=Path(temp)/"fake-root"
            root.mkdir()
            owner=private/"owner-five-stage-completion"/HEAD/PROPOSAL
            owner.mkdir(parents=True)
            state={"head":"c"*40 if previous_head else HEAD}
            calls=[]
            task_ids = [f"{i:064x}" for i in range(1, 86) if i != 39]
            def latest(path):
                return {"gitHead":state["head"],"proposalSha256":PROPOSAL}
            def worker(repo, owner_private):
                self.assertEqual(owner_private, private)
                calls.append("owner")
                state["head"]=HEAD
            def audit_sign(private):
                calls.append("audit")
                (owner/auto._AUDIT_RECEIPT).write_text("{}")
                return {"independentlyAcceptedAcademicTasks":2,
                        "pendingMcqDistractorScienceTasks":25}
            def a3_admit(private):
                calls.append("a3")
                if raise_a3:
                    raise ValueError("ACTUAL_A3_SCIENTIFIC_PROOF_REQUIRED")
                frontier=private/"long-horizon-development"/auto._A3_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":3}
            def si_admit(private):
                calls.append("a4_a6")
                frontier=private/"long-horizon-development"/auto._SI_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":6,
                        "pendingMcqDistractorScienceTasks":21}
            def newton_admit(private):
                calls.append("a7_a9")
                frontier=private/"long-horizon-development"/auto._NEWTON_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":9,
                        "pendingMcqDistractorScienceTasks":18}
            def glider_admit(private):
                calls.append("a10_a12")
                frontier=private/"long-horizon-development"/auto._GLIDER_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":12,
                        "pendingMcqDistractorScienceTasks":15}
            def third_law_admit(private):
                calls.append("a13_a15")
                frontier=private/"long-horizon-development"/auto._THIRD_LAW_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":15,
                        "pendingMcqDistractorScienceTasks":12,
                        "fullAcademicTasksStillOpen":414}
            def equal_speed_admit(private):
                calls.append("a16_a18")
                frontier=private/"long-horizon-development"/auto._EQUAL_SPEED_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":18,
                        "pendingMcqDistractorScienceTasks":9}
            def equal_energy_admit(private):
                calls.append("a19_a21")
                frontier=private/"long-horizon-development"/auto._EQUAL_ENERGY_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":21,
                        "pendingMcqDistractorScienceTasks":6}
            energy_admit_patch=patch.object(auto,"admit_equal_energy_batch",side_effect=equal_energy_admit)
            energy_verify_patch=patch.object(auto,"verify_equal_energy_batch_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":21,
                              "fullAcademicTasksStillOpen":408,
                              "pendingMcqDistractorScienceTasks":6,
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            energy_admit_patch.start()
            energy_verify_patch.start()
            self.addCleanup(energy_admit_patch.stop)
            self.addCleanup(energy_verify_patch.stop)
            def isolated_pair_admit(private):
                calls.append("a22_a24")
                frontier=private/"long-horizon-development"/auto._ISOLATED_PAIR_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":24,
                        "pendingMcqDistractorScienceTasks":3}
            pair_admit_patch=patch.object(auto,"admit_isolated_pair_batch",side_effect=isolated_pair_admit)
            pair_verify_patch=patch.object(auto,"verify_isolated_pair_batch_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":24,
                              "fullAcademicTasksStillOpen":405,
                              "pendingMcqDistractorScienceTasks":3,
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            pair_admit_patch.start()
            pair_verify_patch.start()
            self.addCleanup(pair_admit_patch.stop)
            self.addCleanup(pair_verify_patch.stop)
            def spring_admit(private):
                calls.append("a25_a27")
                frontier=private/"long-horizon-development"/auto._SPRING_BUFFER_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":27,
                        "pendingMcqDistractorScienceTasks":0}
            spring_admit_patch=patch.object(auto,"admit_spring_buffer_batch",side_effect=spring_admit)
            spring_verify_patch=patch.object(auto,"verify_spring_buffer_batch_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":27,
                              "fullAcademicTasksStillOpen":402,
                              "pendingMcqDistractorScienceTasks":0,
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            spring_admit_patch.start()
            spring_verify_patch.start()
            self.addCleanup(spring_admit_patch.stop)
            self.addCleanup(spring_verify_patch.stop)
            def explanation_admit(private):
                calls.append("a28")
                frontier=private/"long-horizon-development"/auto._VECTOR_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":28,
                        "fullAcademicTasksStillOpen":401}
            explanation_admit_patch=patch.object(auto,"admit_vector_explanation",side_effect=explanation_admit)
            explanation_verify_patch=patch.object(auto,"verify_vector_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":28,
                              "fullAcademicTasksStillOpen":401,
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            explanation_admit_patch.start()
            explanation_verify_patch.start()
            self.addCleanup(explanation_admit_patch.stop)
            self.addCleanup(explanation_verify_patch.stop)
            def si_explanation_admit(private):
                calls.append("a29")
                frontier=private/"long-horizon-development"/auto._SI_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":29,
                        "fullAcademicTasksStillOpen":400}
            si_explanation_admit_patch=patch.object(auto,"admit_si_explanation",side_effect=si_explanation_admit)
            si_explanation_verify_patch=patch.object(auto,"verify_si_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":29,
                              "fullAcademicTasksStillOpen":400,
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            si_explanation_admit_patch.start()
            si_explanation_verify_patch.start()
            self.addCleanup(si_explanation_admit_patch.stop)
            self.addCleanup(si_explanation_verify_patch.stop)
            def newton_explanation_admit(private):
                calls.append("a30")
                frontier=private/"long-horizon-development"/auto._NEWTON_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":30,
                        "fullAcademicTasksStillOpen":399}
            newton_explanation_admit_patch=patch.object(auto,"admit_newton_explanation",side_effect=newton_explanation_admit)
            newton_explanation_verify_patch=patch.object(auto,"verify_newton_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":30,
                              "fullAcademicTasksStillOpen":399,
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            newton_explanation_admit_patch.start()
            newton_explanation_verify_patch.start()
            self.addCleanup(newton_explanation_admit_patch.stop)
            self.addCleanup(newton_explanation_verify_patch.stop)
            def glider_explanation_admit(private):
                calls.append("a31")
                frontier=private/"long-horizon-development"/auto._GLIDER_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":31,
                        "fullAcademicTasksStillOpen":398}
            glider_admit_patch=patch.object(auto,"admit_glider_explanation",side_effect=glider_explanation_admit)
            glider_verify_patch=patch.object(auto,"verify_glider_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":31,
                              "fullAcademicTasksStillOpen":398,
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            glider_admit_patch.start()
            glider_verify_patch.start()
            self.addCleanup(glider_admit_patch.stop)
            self.addCleanup(glider_verify_patch.stop)
            def third_explanation_admit(private):
                calls.append("a32")
                frontier=private/"long-horizon-development"/auto._THIRD_LAW_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":32,
                        "fullAcademicTasksStillOpen":397}
            third_admit_patch=patch.object(auto,"admit_third_law_explanation",side_effect=third_explanation_admit)
            third_verify_patch=patch.object(auto,"verify_third_law_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":32,
                              "fullAcademicTasksStillOpen":397,
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            third_admit_patch.start()
            third_verify_patch.start()
            self.addCleanup(third_admit_patch.stop)
            self.addCleanup(third_verify_patch.stop)
            def speed_explanation_admit(private):
                calls.append("a33")
                frontier=private/"long-horizon-development"/auto._EQUAL_SPEED_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":33,
                        "fullAcademicTasksStillOpen":396}
            speed_admit_patch=patch.object(auto,"admit_equal_speed_explanation",side_effect=speed_explanation_admit)
            speed_verify_patch=patch.object(auto,"verify_equal_speed_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":33,
                              "fullAcademicTasksStillOpen":396,
                              "acceptedAcademicTaskIds":task_ids[:33],
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            speed_admit_patch.start()
            speed_verify_patch.start()
            self.addCleanup(speed_admit_patch.stop)
            self.addCleanup(speed_verify_patch.stop)
            def energy_explanation_admit(private):
                calls.append("a34")
                frontier=private/"long-horizon-development"/auto._EQUAL_ENERGY_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":34,
                        "fullAcademicTasksStillOpen":395}
            energy_explanation_admit_patch=patch.object(auto,"admit_equal_energy_explanation",side_effect=energy_explanation_admit)
            energy_explanation_verify_patch=patch.object(auto,"verify_equal_energy_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":34,
                              "fullAcademicTasksStillOpen":395,
                              "acceptedAcademicTaskIds":task_ids[:34],
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            energy_explanation_admit_patch.start()
            energy_explanation_verify_patch.start()
            self.addCleanup(energy_explanation_admit_patch.stop)
            self.addCleanup(energy_explanation_verify_patch.stop)
            def pair_explanation_admit(private):
                calls.append("a35")
                frontier=private/"long-horizon-development"/auto._ISOLATED_PAIR_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":35,
                        "fullAcademicTasksStillOpen":394}
            pair_explanation_admit_patch=patch.object(auto,"admit_isolated_pair_explanation",side_effect=pair_explanation_admit)
            pair_explanation_verify_patch=patch.object(auto,"verify_isolated_pair_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":35,
                              "fullAcademicTasksStillOpen":394,
                              "acceptedAcademicTaskIds":task_ids[:35],
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            pair_explanation_admit_patch.start()
            pair_explanation_verify_patch.start()
            self.addCleanup(pair_explanation_admit_patch.stop)
            self.addCleanup(pair_explanation_verify_patch.stop)
            def spring_explanation_admit(private):
                calls.append("a36")
                frontier=private/"long-horizon-development"/auto._SPRING_BUFFER_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":36,
                        "fullAcademicTasksStillOpen":393}
            spring_explanation_admit_patch=patch.object(auto,"admit_spring_buffer_explanation",side_effect=spring_explanation_admit)
            spring_explanation_verify_patch=patch.object(auto,"verify_spring_buffer_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":36,
                              "fullAcademicTasksStillOpen":393,
                              "acceptedAcademicTaskIds":task_ids[:36],
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            spring_explanation_admit_patch.start()
            spring_explanation_verify_patch.start()
            self.addCleanup(spring_explanation_admit_patch.stop)
            self.addCleanup(spring_explanation_verify_patch.stop)
            def dimension_explanation_admit(private):
                calls.append("a37")
                frontier=private/"long-horizon-development"/auto._DIMENSION_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":37,
                        "fullAcademicTasksStillOpen":392}
            dimension_explanation_admit_patch=patch.object(auto,"admit_dimension_explanation",side_effect=dimension_explanation_admit)
            dimension_explanation_verify_patch=patch.object(auto,"verify_dimension_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":37,
                              "fullAcademicTasksStillOpen":392,
                              "acceptedAcademicTaskIds":task_ids[:37],
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            dimension_explanation_admit_patch.start()
            dimension_explanation_verify_patch.start()
            self.addCleanup(dimension_explanation_admit_patch.stop)
            self.addCleanup(dimension_explanation_verify_patch.stop)
            def contrast_explanation_admit(private):
                calls.append("a38")
                frontier=private/"long-horizon-development"/auto._CONTRAST_EXPLANATION_FRONTIER
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("{}")
                return {"independentlyAcceptedAcademicTasks":38,
                        "fullAcademicTasksStillOpen":391}
            contrast_explanation_admit_patch=patch.object(auto,"admit_contrast_explanation",side_effect=contrast_explanation_admit)
            contrast_explanation_verify_patch=patch.object(auto,"verify_contrast_explanation_across_git_heads",
                return_value={"independentlyAcceptedAcademicTasks":38,
                              "fullAcademicTasksStillOpen":391,
                              "acceptedAcademicTaskIds":task_ids[:38],
                              "completeAcademicProofGatesStillOpen":90,
                              "fullAcademicActivityPASS":0,
                              "publicationAuthorized":False})
            contrast_explanation_admit_patch.start()
            contrast_explanation_verify_patch.start()
            self.addCleanup(contrast_explanation_admit_patch.stop)
            self.addCleanup(contrast_explanation_verify_patch.stop)
            derivation_readback = {
                "currentGitHead": HEAD,
                "independentlyAcceptedAcademicTasks": 39,
                "fullAcademicTasksStillOpen": 390,
                "acceptedAcademicTaskIds": task_ids[:39],
                "completeAcademicProofGatesStillOpen": 90,
                "fullAcademicActivityPASS": 0,
                "publicationAuthorized": False,
            }

            def derivation_admit(private):
                calls.append("a40")
                frontier = private / "long-horizon-development" / auto._CONSERVATION_DERIVATION_EXPLANATION_FRONTIER
                frontier.write_text("{}")
                return derivation_readback

            self.enterContext(patch.object(auto, "admit_conservation_derivation_explanation", side_effect=derivation_admit))
            self.enterContext(patch.object(auto, "verify_conservation_derivation_explanation_across_git_heads",
                                           return_value=derivation_readback))
            ranking_readback = {
                **derivation_readback,
                "independentlyAcceptedAcademicTasks": 40,
                "fullAcademicTasksStillOpen": 389,
                "acceptedAcademicTaskIds": task_ids[:40],
            }

            def ranking_admit(private):
                calls.append("a41")
                frontier = private / "long-horizon-development" / auto._SIGNED_MOMENTUM_RANKING_EXPLANATION_FRONTIER
                frontier.write_text("{}")
                return ranking_readback

            self.enterContext(patch.object(auto, "admit_signed_momentum_ranking_explanation", side_effect=ranking_admit))
            self.enterContext(patch.object(auto, "verify_signed_momentum_ranking_explanation_across_git_heads",
                                         return_value=ranking_readback))
            magnitude_readback = {
                **ranking_readback,
                "independentlyAcceptedAcademicTasks": 41,
                "fullAcademicTasksStillOpen": 388,
                "acceptedAcademicTaskIds": task_ids[:41],
            }

            def magnitude_admit(private):
                calls.append("a42")
                frontier = private / "long-horizon-development" / auto._MOMENTUM_MAGNITUDE_RANKING_EXPLANATION_FRONTIER
                frontier.write_text("{}")
                return magnitude_readback

            self.enterContext(patch.object(auto, "admit_momentum_magnitude_ranking_explanation",
                                           side_effect=magnitude_admit))
            self.enterContext(patch.object(auto, "verify_momentum_magnitude_ranking_explanation_across_git_heads",
                                           return_value=magnitude_readback))
            selection_readback = {
                **magnitude_readback,
                "independentlyAcceptedAcademicTasks": 42,
                "fullAcademicTasksStillOpen": 387,
                "acceptedAcademicTaskIds": task_ids[:42],
            }

            def selection_admit(private):
                calls.append("a43")
                frontier = private / "long-horizon-development" / auto._CONSERVATION_SELECTION_EXPLANATION_FRONTIER
                frontier.write_text("{}")
                return selection_readback

            self.enterContext(patch.object(auto, "admit_conservation_selection_explanation",
                                           side_effect=selection_admit))
            self.enterContext(patch.object(auto, "verify_conservation_selection_explanation_across_git_heads",
                                           return_value=selection_readback))
            mechanics_readback = {
                **selection_readback,
                "independentlyAcceptedAcademicTasks": 43,
                "fullAcademicTasksStillOpen": 386,
                "acceptedAcademicTaskIds": task_ids[:43],
            }

            def mechanics_admit(private):
                calls.append("a44")
                frontier = private / "long-horizon-development" / auto._MECHANICS_MODELS_EXPLANATION_FRONTIER
                frontier.write_text("{}")
                return mechanics_readback

            self.enterContext(patch.object(auto, "admit_mechanics_models_explanation", side_effect=mechanics_admit))
            self.enterContext(patch.object(auto, "verify_mechanics_models_explanation_across_git_heads",
                                           return_value=mechanics_readback))
            meaning_readback = {
                **mechanics_readback,
                "status": "SYNTHETIC_VECTOR_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 44,
                "fullAcademicTasksStillOpen": 385,
                "acceptedAcademicTaskIds": task_ids[:44],
                "newProviderCalls": 0,
            }

            def meaning_admit(private):
                calls.append("a45")
                frontier = private / "long-horizon-development" / auto._VECTOR_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return meaning_readback

            self.enterContext(patch.object(auto, "admit_vector_option_meaning", side_effect=meaning_admit))
            self.enterContext(patch.object(auto, "verify_vector_option_meaning_across_git_heads",
                                           return_value=meaning_readback))
            si_meaning_readback = {
                **meaning_readback,
                "status": "SYNTHETIC_SI_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 45,
                "fullAcademicTasksStillOpen": 384,
                "acceptedAcademicTaskIds": task_ids[:45],
            }

            def si_meaning_admit(private):
                calls.append("a46")
                frontier = private / "long-horizon-development" / auto._SI_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return si_meaning_readback

            self.enterContext(patch.object(auto, "admit_si_explanation_meaning", side_effect=si_meaning_admit))
            self.enterContext(patch.object(auto, "verify_si_explanation_meaning_across_git_heads",
                                           return_value=si_meaning_readback))
            si_option_readback = {
                **si_meaning_readback,
                "status": "SYNTHETIC_SI_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 46,
                "fullAcademicTasksStillOpen": 383,
                "acceptedAcademicTaskIds": task_ids[:46],
            }

            def si_option_admit(private):
                calls.append("a47")
                frontier = private / "long-horizon-development" / auto._SI_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return si_option_readback

            self.enterContext(patch.object(auto, "admit_si_option_meaning", side_effect=si_option_admit))
            self.enterContext(patch.object(auto, "verify_si_option_meaning_across_git_heads",
                                           return_value=si_option_readback))
            si_prompt_readback = {
                **si_option_readback,
                "status": "SYNTHETIC_SI_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 47,
                "fullAcademicTasksStillOpen": 382,
                "acceptedAcademicTaskIds": task_ids[:47],
            }

            def si_prompt_admit(private):
                calls.append("a48")
                frontier = private / "long-horizon-development" / auto._SI_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return si_prompt_readback

            self.enterContext(patch.object(auto, "admit_si_prompt_meaning", side_effect=si_prompt_admit))
            self.enterContext(patch.object(auto, "verify_si_prompt_meaning_across_git_heads",
                                           return_value=si_prompt_readback))
            newton_meaning_readback = {
                **si_prompt_readback,
                "status": "SYNTHETIC_NEWTON_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 48,
                "fullAcademicTasksStillOpen": 381,
                "acceptedAcademicTaskIds": task_ids[:48],
            }

            def newton_meaning_admit(private):
                calls.append("a49")
                frontier = private / "long-horizon-development" / auto._NEWTON_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return newton_meaning_readback

            self.enterContext(patch.object(auto, "admit_newton_explanation_meaning", side_effect=newton_meaning_admit))
            self.enterContext(patch.object(auto, "verify_newton_explanation_meaning_across_git_heads",
                                           return_value=newton_meaning_readback))
            newton_option_readback = {
                **newton_meaning_readback,
                "status": "SYNTHETIC_NEWTON_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 49,
                "fullAcademicTasksStillOpen": 380,
                "acceptedAcademicTaskIds": task_ids[:49],
            }

            def newton_option_admit(private):
                calls.append("a50")
                frontier = private / "long-horizon-development" / auto._NEWTON_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return newton_option_readback

            self.enterContext(patch.object(auto, "admit_newton_option_meaning", side_effect=newton_option_admit))
            self.enterContext(patch.object(auto, "verify_newton_option_meaning_across_git_heads",
                                           return_value=newton_option_readback))
            newton_prompt_readback = {
                **newton_option_readback,
                "status": "SYNTHETIC_NEWTON_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 50,
                "fullAcademicTasksStillOpen": 379,
                "acceptedAcademicTaskIds": task_ids[:50],
            }

            def newton_prompt_admit(private):
                calls.append("a51")
                frontier = private / "long-horizon-development" / auto._NEWTON_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return newton_prompt_readback

            self.enterContext(patch.object(auto, "admit_newton_prompt_meaning", side_effect=newton_prompt_admit))
            self.enterContext(patch.object(auto, "verify_newton_prompt_meaning_across_git_heads",
                                           return_value=newton_prompt_readback))
            glider_explanation_readback = {
                **newton_prompt_readback,
                "status": "SYNTHETIC_GLIDER_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 51,
                "fullAcademicTasksStillOpen": 378,
                "acceptedAcademicTaskIds": task_ids[:51],
            }

            def glider_explanation_admit(private):
                calls.append("a52")
                frontier = private / "long-horizon-development" / auto._GLIDER_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return glider_explanation_readback

            self.enterContext(patch.object(auto, "admit_glider_explanation_meaning", side_effect=glider_explanation_admit))
            self.enterContext(patch.object(auto, "verify_glider_explanation_meaning_across_git_heads",
                                           return_value=glider_explanation_readback))
            glider_option_readback = {
                **glider_explanation_readback,
                "status": "SYNTHETIC_GLIDER_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 52,
                "fullAcademicTasksStillOpen": 377,
                "acceptedAcademicTaskIds": task_ids[:52],
            }

            def glider_option_admit(private):
                calls.append("a53")
                frontier = private / "long-horizon-development" / auto._GLIDER_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return glider_option_readback

            self.enterContext(patch.object(auto, "admit_glider_option_meaning", side_effect=glider_option_admit))
            self.enterContext(patch.object(auto, "verify_glider_option_meaning_across_git_heads",
                                           return_value=glider_option_readback))
            third_law_meaning_readback = {
                **glider_option_readback,
                "status": "SYNTHETIC_THIRD_LAW_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 53,
                "fullAcademicTasksStillOpen": 376,
                "acceptedAcademicTaskIds": task_ids[:53],
            }

            def third_law_meaning_admit(private):
                calls.append("a54")
                frontier = private / "long-horizon-development" / auto._THIRD_LAW_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return third_law_meaning_readback

            self.enterContext(patch.object(auto, "admit_third_law_explanation_meaning", side_effect=third_law_meaning_admit))
            self.enterContext(patch.object(auto, "verify_third_law_explanation_meaning_across_git_heads",
                                           return_value=third_law_meaning_readback))
            third_law_option_readback = {
                **third_law_meaning_readback,
                "status": "SYNTHETIC_THIRD_LAW_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 54,
                "fullAcademicTasksStillOpen": 375,
                "acceptedAcademicTaskIds": task_ids[:54],
            }

            def third_law_option_admit(private):
                calls.append("a55")
                frontier = private / "long-horizon-development" / auto._THIRD_LAW_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return third_law_option_readback

            self.enterContext(patch.object(auto, "admit_third_law_option_meaning", side_effect=third_law_option_admit))
            self.enterContext(patch.object(auto, "verify_third_law_option_meaning_across_git_heads",
                                           return_value=third_law_option_readback))
            third_law_prompt_readback = {
                **third_law_option_readback,
                "status": "SYNTHETIC_THIRD_LAW_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 55,
                "fullAcademicTasksStillOpen": 374,
                "acceptedAcademicTaskIds": task_ids[:55],
            }

            def third_law_prompt_admit(private):
                calls.append("a56")
                frontier = private / "long-horizon-development" / auto._THIRD_LAW_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return third_law_prompt_readback

            self.enterContext(patch.object(auto, "admit_third_law_prompt_meaning", side_effect=third_law_prompt_admit))
            self.enterContext(patch.object(auto, "verify_third_law_prompt_meaning_across_git_heads",
                                           return_value=third_law_prompt_readback))
            equal_speed_meaning_readback = {
                **third_law_prompt_readback,
                "status": "SYNTHETIC_EQUAL_SPEED_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 56,
                "fullAcademicTasksStillOpen": 373,
                "acceptedAcademicTaskIds": task_ids[:56],
            }

            def equal_speed_meaning_admit(private):
                calls.append("a57")
                frontier = private / "long-horizon-development" / auto._EQUAL_SPEED_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return equal_speed_meaning_readback

            self.enterContext(patch.object(auto, "admit_equal_speed_explanation_meaning", side_effect=equal_speed_meaning_admit))
            self.enterContext(patch.object(auto, "verify_equal_speed_explanation_meaning_across_git_heads",
                                           return_value=equal_speed_meaning_readback))
            equal_speed_option_readback = {
                **equal_speed_meaning_readback,
                "status": "SYNTHETIC_EQUAL_SPEED_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 57,
                "fullAcademicTasksStillOpen": 372,
                "acceptedAcademicTaskIds": task_ids[:57],
            }

            def equal_speed_option_admit(private):
                calls.append("a58")
                frontier = private / "long-horizon-development" / auto._EQUAL_SPEED_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return equal_speed_option_readback

            self.enterContext(patch.object(auto, "admit_equal_speed_option_meaning", side_effect=equal_speed_option_admit))
            self.enterContext(patch.object(auto, "verify_equal_speed_option_meaning_across_git_heads",
                                           return_value=equal_speed_option_readback))
            equal_speed_prompt_readback = {
                **equal_speed_option_readback,
                "status": "SYNTHETIC_EQUAL_SPEED_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 58,
                "fullAcademicTasksStillOpen": 371,
                "acceptedAcademicTaskIds": task_ids[:58],
            }

            def equal_speed_prompt_admit(private):
                calls.append("a59")
                frontier = private / "long-horizon-development" / auto._EQUAL_SPEED_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return equal_speed_prompt_readback

            self.enterContext(patch.object(auto, "admit_equal_speed_prompt_meaning", side_effect=equal_speed_prompt_admit))
            self.enterContext(patch.object(auto, "verify_equal_speed_prompt_meaning_across_git_heads",
                                           return_value=equal_speed_prompt_readback))
            equal_energy_meaning_readback = {
                **equal_speed_prompt_readback,
                "status": "SYNTHETIC_EQUAL_ENERGY_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 59,
                "fullAcademicTasksStillOpen": 370,
                "acceptedAcademicTaskIds": task_ids[:59],
            }

            def equal_energy_meaning_admit(private):
                calls.append("a60")
                frontier = private / "long-horizon-development" / auto._EQUAL_ENERGY_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return equal_energy_meaning_readback

            self.enterContext(patch.object(auto, "admit_equal_energy_explanation_meaning", side_effect=equal_energy_meaning_admit))
            self.enterContext(patch.object(auto, "verify_equal_energy_explanation_meaning_across_git_heads",
                                           return_value=equal_energy_meaning_readback))
            equal_energy_option_readback = {
                **equal_energy_meaning_readback,
                "status": "SYNTHETIC_EQUAL_ENERGY_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 60,
                "fullAcademicTasksStillOpen": 369,
                "acceptedAcademicTaskIds": task_ids[:60],
            }

            def equal_energy_option_admit(private):
                calls.append("a61")
                frontier = private / "long-horizon-development" / auto._EQUAL_ENERGY_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return equal_energy_option_readback

            self.enterContext(patch.object(auto, "admit_equal_energy_option_meaning", side_effect=equal_energy_option_admit))
            self.enterContext(patch.object(auto, "verify_equal_energy_option_meaning_across_git_heads",
                                           return_value=equal_energy_option_readback))
            isolated_pair_meaning_readback = {
                **equal_energy_option_readback,
                "status": "SYNTHETIC_ISOLATED_PAIR_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 61,
                "fullAcademicTasksStillOpen": 368,
                "acceptedAcademicTaskIds": task_ids[:61],
            }

            def isolated_pair_meaning_admit(private):
                calls.append("a62")
                frontier = private / "long-horizon-development" / auto._ISOLATED_PAIR_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return isolated_pair_meaning_readback

            self.enterContext(patch.object(auto, "admit_isolated_pair_explanation_meaning", side_effect=isolated_pair_meaning_admit))
            self.enterContext(patch.object(auto, "verify_isolated_pair_explanation_meaning_across_git_heads",
                                           return_value=isolated_pair_meaning_readback))
            isolated_pair_option_readback = {
                **isolated_pair_meaning_readback,
                "status": "SYNTHETIC_ISOLATED_PAIR_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 62,
                "fullAcademicTasksStillOpen": 367,
                "acceptedAcademicTaskIds": task_ids[:62],
            }

            def isolated_pair_option_admit(private):
                calls.append("a63")
                frontier = private / "long-horizon-development" / auto._ISOLATED_PAIR_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return isolated_pair_option_readback

            self.enterContext(patch.object(auto, "admit_isolated_pair_option_meaning", side_effect=isolated_pair_option_admit))
            self.enterContext(patch.object(auto, "verify_isolated_pair_option_meaning_across_git_heads",
                                           return_value=isolated_pair_option_readback))
            isolated_pair_prompt_readback = {
                **isolated_pair_option_readback,
                "status": "SYNTHETIC_ISOLATED_PAIR_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 63,
                "fullAcademicTasksStillOpen": 366,
                "acceptedAcademicTaskIds": task_ids[:63],
            }

            def isolated_pair_prompt_admit(private):
                calls.append("a64")
                frontier = private / "long-horizon-development" / auto._ISOLATED_PAIR_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return isolated_pair_prompt_readback

            self.enterContext(patch.object(auto, "admit_isolated_pair_prompt_meaning", side_effect=isolated_pair_prompt_admit))
            self.enterContext(patch.object(auto, "verify_isolated_pair_prompt_meaning_across_git_heads",
                                           return_value=isolated_pair_prompt_readback))
            spring_buffer_meaning_readback = {
                **isolated_pair_prompt_readback,
                "status": "SYNTHETIC_SPRING_BUFFER_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 64,
                "fullAcademicTasksStillOpen": 365,
                "acceptedAcademicTaskIds": task_ids[:64],
            }

            def spring_buffer_meaning_admit(private):
                calls.append("a65")
                frontier = private / "long-horizon-development" / auto._SPRING_BUFFER_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return spring_buffer_meaning_readback

            self.enterContext(patch.object(auto, "admit_spring_buffer_explanation_meaning",
                                           side_effect=spring_buffer_meaning_admit))
            self.enterContext(patch.object(auto, "verify_spring_buffer_explanation_meaning_across_git_heads",
                                           return_value=spring_buffer_meaning_readback))
            spring_buffer_option_readback = {
                **spring_buffer_meaning_readback,
                "status": "SYNTHETIC_SPRING_BUFFER_OPTION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 65,
                "fullAcademicTasksStillOpen": 364,
                "acceptedAcademicTaskIds": task_ids[:65],
            }

            def spring_buffer_option_admit(private):
                calls.append("a66")
                frontier = private / "long-horizon-development" / auto._SPRING_BUFFER_OPTION_MEANING_FRONTIER
                frontier.write_text("{}")
                return spring_buffer_option_readback

            self.enterContext(patch.object(auto, "admit_spring_buffer_option_meaning",
                                           side_effect=spring_buffer_option_admit))
            self.enterContext(patch.object(auto, "verify_spring_buffer_option_meaning_across_git_heads",
                                           return_value=spring_buffer_option_readback))
            spring_buffer_prompt_readback = {
                **spring_buffer_option_readback,
                "status": "SYNTHETIC_SPRING_BUFFER_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 66,
                "fullAcademicTasksStillOpen": 363,
                "acceptedAcademicTaskIds": task_ids[:66],
            }

            def spring_buffer_prompt_admit(private):
                calls.append("a67")
                frontier = private / "long-horizon-development" / auto._SPRING_BUFFER_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return spring_buffer_prompt_readback

            self.enterContext(patch.object(auto, "admit_spring_buffer_prompt_meaning",
                                           side_effect=spring_buffer_prompt_admit))
            self.enterContext(patch.object(auto, "verify_spring_buffer_prompt_meaning_across_git_heads",
                                           return_value=spring_buffer_prompt_readback))
            classification_prompt_readback = {
                **spring_buffer_prompt_readback,
                "status": "SYNTHETIC_CLASSIFICATION_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 67,
                "fullAcademicTasksStillOpen": 362,
                "acceptedAcademicTaskIds": task_ids[:67],
            }

            def classification_prompt_admit(private):
                calls.append("a68")
                frontier = private / "long-horizon-development" / auto._CLASSIFICATION_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return classification_prompt_readback

            self.enterContext(patch.object(auto, "admit_classification_prompt_meaning",
                                           side_effect=classification_prompt_admit))
            self.enterContext(patch.object(auto, "verify_classification_prompt_meaning_across_git_heads",
                                           return_value=classification_prompt_readback))
            answer_logic_readback = {
                **classification_prompt_readback,
                "status": "SYNTHETIC_CLASSIFICATION_ANSWER_LOGIC_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 68,
                "fullAcademicTasksStillOpen": 361,
                "acceptedAcademicTaskIds": task_ids[:68],
            }

            def answer_logic_admit(private):
                calls.append("a69")
                frontier = private / "long-horizon-development" / auto._CLASSIFICATION_ANSWER_LOGIC_MEANING_FRONTIER
                frontier.write_text("{}")
                return answer_logic_readback

            self.enterContext(patch.object(auto, "admit_classification_answer_logic_meaning",
                                           side_effect=answer_logic_admit))
            self.enterContext(patch.object(auto, "verify_classification_answer_logic_meaning_across_git_heads",
                                           return_value=answer_logic_readback))
            dimension_prompt_readback = {
                **answer_logic_readback,
                "status": "SYNTHETIC_DIMENSION_MATCH_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 69,
                "fullAcademicTasksStillOpen": 360,
                "acceptedAcademicTaskIds": task_ids[:69],
            }

            def dimension_prompt_admit(private):
                calls.append("a70")
                frontier = private / "long-horizon-development" / auto._DIMENSION_MATCH_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return dimension_prompt_readback

            self.enterContext(patch.object(auto, "admit_dimension_match_prompt_meaning",
                                           side_effect=dimension_prompt_admit))
            self.enterContext(patch.object(auto, "verify_dimension_match_prompt_meaning_across_git_heads",
                                           return_value=dimension_prompt_readback))
            dimension_logic_readback = {
                **dimension_prompt_readback,
                "status": "SYNTHETIC_DIMENSION_MATCH_ANSWER_LOGIC_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 70,
                "fullAcademicTasksStillOpen": 359,
                "acceptedAcademicTaskIds": task_ids[:70],
            }

            def dimension_logic_admit(private):
                calls.append("a71")
                frontier = private / "long-horizon-development" / auto._DIMENSION_MATCH_ANSWER_LOGIC_MEANING_FRONTIER
                frontier.write_text("{}")
                return dimension_logic_readback

            self.enterContext(patch.object(auto, "admit_dimension_match_answer_logic_meaning",
                                           side_effect=dimension_logic_admit))
            self.enterContext(patch.object(auto, "verify_dimension_match_answer_logic_meaning_across_git_heads",
                                           return_value=dimension_logic_readback))
            dimension_explanation_readback = {
                **dimension_logic_readback,
                "status": "SYNTHETIC_DIMENSION_MATCH_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 71,
                "fullAcademicTasksStillOpen": 358,
                "acceptedAcademicTaskIds": task_ids[:71],
            }

            def dimension_explanation_admit(private):
                calls.append("a72")
                frontier = private / "long-horizon-development" / auto._DIMENSION_MATCH_EXPLANATION_MEANING_FRONTIER
                frontier.write_text("{}")
                return dimension_explanation_readback

            self.enterContext(patch.object(auto, "admit_dimension_match_explanation_meaning",
                                           side_effect=dimension_explanation_admit))
            self.enterContext(patch.object(auto, "verify_dimension_match_explanation_meaning_across_git_heads",
                                           return_value=dimension_explanation_readback))
            properties_prompt_readback = {
                **dimension_explanation_readback,
                "status": "SYNTHETIC_MOMENTUM_PROPERTIES_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 72,
                "fullAcademicTasksStillOpen": 357,
                "acceptedAcademicTaskIds": task_ids[:72],
            }

            def properties_prompt_admit(private):
                calls.append("a73")
                frontier = private / "long-horizon-development" / auto._MOMENTUM_PROPERTIES_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return properties_prompt_readback

            self.enterContext(patch.object(auto, "admit_momentum_properties_prompt_meaning",
                                           side_effect=properties_prompt_admit))
            self.enterContext(patch.object(auto, "verify_momentum_properties_prompt_meaning_across_git_heads",
                                           return_value=properties_prompt_readback))
            properties_logic_readback = {
                **properties_prompt_readback,
                "status": "SYNTHETIC_MOMENTUM_PROPERTIES_ANSWER_LOGIC_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 73,
                "fullAcademicTasksStillOpen": 356,
                "acceptedAcademicTaskIds": task_ids[:73],
            }

            def properties_logic_admit(private):
                calls.append("a74")
                frontier = private / "long-horizon-development" / auto._MOMENTUM_PROPERTIES_ANSWER_LOGIC_MEANING_FRONTIER
                frontier.write_text("{}")
                return properties_logic_readback

            self.enterContext(patch.object(auto, "admit_momentum_properties_answer_logic_meaning",
                                           side_effect=properties_logic_admit))
            self.enterContext(patch.object(auto, "verify_momentum_properties_answer_logic_meaning_across_git_heads",
                                           return_value=properties_logic_readback))
            contrast_prompt_readback = {
                **properties_logic_readback,
                "status": "SYNTHETIC_CONTRAST_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 74,
                "fullAcademicTasksStillOpen": 355,
                "acceptedAcademicTaskIds": task_ids[:74],
            }

            def contrast_prompt_admit(private):
                calls.append("a75")
                frontier = private / "long-horizon-development" / auto._CONTRAST_PROMPT_MEANING_FRONTIER
                frontier.write_text("{}")
                return contrast_prompt_readback

            self.enterContext(patch.object(auto, "admit_contrast_prompt_meaning", side_effect=contrast_prompt_admit))
            self.enterContext(patch.object(auto, "verify_contrast_prompt_meaning_across_git_heads",
                                           return_value=contrast_prompt_readback))
            contrast_logic_readback = {
                **contrast_prompt_readback,
                "status": "SYNTHETIC_CONTRAST_ANSWER_LOGIC_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 75,
                "fullAcademicTasksStillOpen": 354,
                "acceptedAcademicTaskIds": task_ids[:75],
            }

            def contrast_logic_admit(private):
                calls.append("a76")
                frontier = private / "long-horizon-development" / auto._CONTRAST_ANSWER_LOGIC_MEANING_FRONTIER
                frontier.write_text("{}")
                return contrast_logic_readback

            self.enterContext(patch.object(auto, "admit_contrast_answer_logic_meaning", side_effect=contrast_logic_admit))
            self.enterContext(patch.object(auto, "verify_contrast_answer_logic_meaning_across_git_heads",
                                           return_value=contrast_logic_readback))
            derivation_logic_readback = {
                **contrast_logic_readback,
                "status": "SYNTHETIC_CONSERVATION_DERIVATION_ANSWER_LOGIC_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 76,
                "fullAcademicTasksStillOpen": 353,
                "acceptedAcademicTaskIds": task_ids[:76],
            }

            def derivation_logic_admit(private):
                calls.append("a77")
                path = private / "long-horizon-development" / auto._CONSERVATION_DERIVATION_ANSWER_LOGIC_MEANING_FRONTIER
                path.write_text("{}")
                return derivation_logic_readback

            self.enterContext(patch.object(auto, "admit_conservation_derivation_answer_logic_meaning",
                                           side_effect=derivation_logic_admit))
            self.enterContext(patch.object(auto, "verify_conservation_derivation_answer_logic_meaning_across_git_heads",
                                           return_value=derivation_logic_readback))
            derivation_prompt_readback = {
                **derivation_logic_readback,
                "status": "SYNTHETIC_CONSERVATION_DERIVATION_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 77,
                "fullAcademicTasksStillOpen": 352,
                "acceptedAcademicTaskIds": task_ids[:77],
            }

            def derivation_prompt_admit(private):
                calls.append("a78")
                path = private / "long-horizon-development" / auto._CONSERVATION_DERIVATION_PROMPT_MEANING_FRONTIER
                path.write_text("{}")
                return derivation_prompt_readback

            self.enterContext(patch.object(auto, "admit_conservation_derivation_prompt_meaning",
                                           side_effect=derivation_prompt_admit))
            self.enterContext(patch.object(auto, "verify_conservation_derivation_prompt_meaning_across_git_heads",
                                           return_value=derivation_prompt_readback))
            derivation_explanation_readback = {
                **derivation_prompt_readback,
                "status": "SYNTHETIC_CONSERVATION_DERIVATION_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 78,
                "fullAcademicTasksStillOpen": 351,
                "acceptedAcademicTaskIds": task_ids[:78],
            }

            def derivation_explanation_admit(private):
                calls.append("a79")
                path = private / "long-horizon-development" / auto._CONSERVATION_DERIVATION_EXPLANATION_MEANING_FRONTIER
                path.write_text("{}")
                return derivation_explanation_readback

            self.enterContext(patch.object(auto, "admit_conservation_derivation_explanation_meaning",
                                           side_effect=derivation_explanation_admit))
            self.enterContext(patch.object(auto, "verify_conservation_derivation_explanation_meaning_across_git_heads",
                                           return_value=derivation_explanation_readback))
            ranking_explanation_readback = {
                **derivation_explanation_readback,
                "status": "SYNTHETIC_SIGNED_MOMENTUM_RANKING_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 79,
                "fullAcademicTasksStillOpen": 350,
                "acceptedAcademicTaskIds": task_ids[:79],
            }

            def ranking_explanation_admit(private):
                calls.append("a80")
                path = private / "long-horizon-development" / auto._SIGNED_MOMENTUM_RANKING_EXPLANATION_MEANING_FRONTIER
                path.write_text("{}")
                return ranking_explanation_readback

            self.enterContext(patch.object(auto, "admit_signed_momentum_ranking_explanation_meaning",
                                           side_effect=ranking_explanation_admit))
            self.enterContext(patch.object(auto, "verify_signed_momentum_ranking_explanation_meaning_across_git_heads",
                                           return_value=ranking_explanation_readback))
            ranking_prompt_readback = {
                **ranking_explanation_readback,
                "status": "SYNTHETIC_SIGNED_MOMENTUM_RANKING_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 80,
                "fullAcademicTasksStillOpen": 349,
                "acceptedAcademicTaskIds": task_ids[:80],
            }

            def ranking_prompt_admit(private):
                calls.append("a81")
                path = private / "long-horizon-development" / auto._SIGNED_MOMENTUM_RANKING_PROMPT_MEANING_FRONTIER
                path.write_text("{}")
                return ranking_prompt_readback

            self.enterContext(patch.object(auto, "admit_signed_momentum_ranking_prompt_meaning",
                                           side_effect=ranking_prompt_admit))
            self.enterContext(patch.object(auto, "verify_signed_momentum_ranking_prompt_meaning_across_git_heads",
                                           return_value=ranking_prompt_readback))
            magnitude_prompt_readback = {
                **ranking_prompt_readback,
                "status": "SYNTHETIC_MOMENTUM_MAGNITUDE_RANKING_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 81,
                "fullAcademicTasksStillOpen": 348,
                "acceptedAcademicTaskIds": task_ids[:81],
            }

            def magnitude_prompt_admit(private):
                calls.append("a82")
                path = private / "long-horizon-development" / auto._MOMENTUM_MAGNITUDE_RANKING_PROMPT_MEANING_FRONTIER
                path.write_text("{}")
                return magnitude_prompt_readback

            self.enterContext(patch.object(auto, "admit_momentum_magnitude_ranking_prompt_meaning",
                                           side_effect=magnitude_prompt_admit))
            self.enterContext(patch.object(auto, "verify_momentum_magnitude_ranking_prompt_meaning_across_git_heads",
                                           return_value=magnitude_prompt_readback))
            magnitude_explanation_readback = {
                **magnitude_prompt_readback,
                "status": "SYNTHETIC_MOMENTUM_MAGNITUDE_RANKING_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 82,
                "fullAcademicTasksStillOpen": 347,
                "acceptedAcademicTaskIds": task_ids[:82],
            }

            def magnitude_explanation_admit(private):
                calls.append("a83")
                path = private / "long-horizon-development" / auto._MOMENTUM_MAGNITUDE_RANKING_EXPLANATION_MEANING_FRONTIER
                path.write_text("{}")
                return magnitude_explanation_readback

            self.enterContext(patch.object(auto, "admit_momentum_magnitude_ranking_explanation_meaning",
                                           side_effect=magnitude_explanation_admit))
            self.enterContext(patch.object(auto, "verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads",
                                           return_value=magnitude_explanation_readback))
            selection_prompt_readback = {
                **magnitude_explanation_readback,
                "status": "SYNTHETIC_CONSERVATION_SELECTION_PROMPT_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 83,
                "fullAcademicTasksStillOpen": 346,
                "acceptedAcademicTaskIds": task_ids[:83],
            }

            def selection_prompt_admit(private):
                calls.append("a84")
                path = private / "long-horizon-development" / auto._CONSERVATION_SELECTION_PROMPT_MEANING_FRONTIER
                path.write_text("{}")
                return selection_prompt_readback

            self.enterContext(patch.object(auto, "admit_conservation_selection_prompt_meaning",
                                           side_effect=selection_prompt_admit))
            self.enterContext(patch.object(auto, "verify_conservation_selection_prompt_meaning_across_git_heads",
                                           return_value=selection_prompt_readback))
            selection_logic_readback = {
                **selection_prompt_readback,
                "status": "SYNTHETIC_CONSERVATION_SELECTION_ANSWER_LOGIC_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 84,
                "fullAcademicTasksStillOpen": 345,
                "acceptedAcademicTaskIds": task_ids,
            }

            def selection_logic_admit(private):
                calls.append("a85")
                path = private / "long-horizon-development" / auto._CONSERVATION_SELECTION_ANSWER_LOGIC_MEANING_FRONTIER
                path.write_text("{}")
                return selection_logic_readback

            self.enterContext(patch.object(auto, "admit_conservation_selection_answer_logic_meaning",
                                           side_effect=selection_logic_admit))
            self.enterContext(patch.object(auto, "verify_conservation_selection_answer_logic_meaning_across_git_heads",
                                           return_value=selection_logic_readback))
            selection_explanation_readback = {
                **selection_logic_readback,
                "status": "SYNTHETIC_CONSERVATION_SELECTION_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks": 85,
                "fullAcademicTasksStillOpen": 344,
                "acceptedAcademicTaskIds": [*task_ids, f"{86:064x}"],
            }

            def selection_explanation_admit(private):
                calls.append("a86")
                path = private / "long-horizon-development" / auto._CONSERVATION_SELECTION_EXPLANATION_MEANING_FRONTIER
                path.write_text("{}")
                return selection_explanation_readback

            self.enterContext(patch.object(auto, "admit_conservation_selection_explanation_meaning",
                                           side_effect=selection_explanation_admit))
            self.enterContext(patch.object(auto, "verify_conservation_selection_explanation_meaning_across_git_heads",
                                           return_value=selection_explanation_readback))
            mechanics_prompt_readback = {
                **selection_explanation_readback,
                "acceptedAcademicTaskIds": [*selection_explanation_readback["acceptedAcademicTaskIds"], f"{87:064x}"],
                "independentlyAcceptedAcademicTasks": 86,
                "fullAcademicTasksStillOpen": 343,
            }

            def mechanics_prompt_admit(*, private):
                calls.append("a87")
                path = private / "long-horizon-development" / auto._MECHANICS_MODELS_PROMPT_MEANING_FRONTIER
                path.write_text("{}")
                return mechanics_prompt_readback

            self.enterContext(patch.object(auto, "admit_mechanics_models_prompt_meaning", side_effect=mechanics_prompt_admit))
            self.enterContext(patch.object(auto, "verify_mechanics_models_prompt_meaning_across_git_heads",
                                           return_value=mechanics_prompt_readback))
            mechanics_explanation_readback = {
                **mechanics_prompt_readback,
                "status":"SYNTHETIC_MECHANICS_MODELS_EXPLANATION_MEANING_REVERIFIED",
                "independentlyAcceptedAcademicTasks":87,
                "fullAcademicTasksStillOpen":342,
                "acceptedAcademicTaskIds":[*mechanics_prompt_readback["acceptedAcademicTaskIds"],f"{88:064x}"],
            }

            def mechanics_explanation_admit(*, private):
                calls.append("a88")
                path=private/"long-horizon-development"/auto._MECHANICS_MODELS_EXPLANATION_MEANING_FRONTIER
                path.write_text("{}")
                return mechanics_explanation_readback

            self.enterContext(patch.object(auto,"admit_mechanics_models_explanation_meaning",
                                          side_effect=mechanics_explanation_admit))
            self.enterContext(patch.object(auto,"verify_mechanics_models_explanation_meaning_across_git_heads",
                                          return_value=mechanics_explanation_readback))
            # Keep the existing synthetic flow test from touching owner-only
            # Serway. Real BSA314 preflight and negative tests are separate.
            preflight_patch=patch.object(
                auto,"preflight_next_a28_before_rebuild",
                return_value={"status":"SYNTHETIC_PREFLIGHT_NOT_ACADEMIC_PASS",
                              "academicAcceptanceAdvanced":False})
            preflight_patch.start()
            self.addCleanup(preflight_patch.stop)
            with (patch.object(auto,"_git_info",return_value=(HEAD,"feature")),
                  patch.object(auto,"_git_clean",return_value=True),
                  patch.object(auto,"_hosted_runs",return_value=[]),
                  patch.object(auto,"_exact_ci_success",
                               return_value=not failed_ci),
                  patch.object(auto,"read_long_horizon_development",
                               side_effect=latest),
                  patch.object(auto,"_owner_advance_worker",side_effect=worker),
                  patch.object(auto,"sign_registry_audit",side_effect=audit_sign),
                  patch.object(auto,"verify_registry_audit",
                    return_value={"independentlyAcceptedAcademicTasks":2,
                                  "pendingMcqDistractorScienceTasks":25}),
                  patch.object(auto,"admit_new_scientific_batch",
                               side_effect=a3_admit),
                  patch.object(auto,"verify_academic_batch_across_git_heads",
                    return_value={"independentlyAcceptedAcademicTasks":3,
                                  "fullAcademicTasksStillOpen":426}),
                  patch.object(auto,"admit_si_unit_science_batch",
                               side_effect=si_admit),
                  patch.object(auto,"verify_si_unit_batch_across_git_heads",
                    return_value={"independentlyAcceptedAcademicTasks":6,
                                  "fullAcademicTasksStillOpen":423,
                                  "completeAcademicProofGatesStillOpen":90,
                                  "fullAcademicActivityPASS":0,
                                  "publicationAuthorized":False}),
                  patch.object(auto,"admit_newton_source_bound_batch",
                               side_effect=newton_admit),
                  patch.object(auto,"verify_newton_batch_across_git_heads",
                    return_value={"independentlyAcceptedAcademicTasks":9,
                                  "fullAcademicTasksStillOpen":420,
                                  "completeAcademicProofGatesStillOpen":90,
                                  "fullAcademicActivityPASS":0,
                                  "publicationAuthorized":False}),
                  patch.object(auto,"admit_paired_glider_batch",
                               side_effect=glider_admit),
                  patch.object(auto,"verify_paired_glider_batch_across_git_heads",
                    return_value={"independentlyAcceptedAcademicTasks":12,
                                  "fullAcademicTasksStillOpen":417,
                                  "completeAcademicProofGatesStillOpen":90,
                                  "fullAcademicActivityPASS":0,
                                  "publicationAuthorized":False}),
                  patch.object(auto,"admit_third_law_batch",
                               side_effect=third_law_admit),
                  patch.object(auto,"verify_third_law_batch_across_git_heads",
                    return_value={"independentlyAcceptedAcademicTasks":15,
                                  "fullAcademicTasksStillOpen":414,
                                  "pendingMcqDistractorScienceTasks":12,
                                  "completeAcademicProofGatesStillOpen":90,
                                  "fullAcademicActivityPASS":0,
                                  "publicationAuthorized":False}),
                  patch.object(auto,"admit_equal_speed_batch",
                               side_effect=equal_speed_admit),
                  patch.object(auto,"verify_equal_speed_batch_across_git_heads",
                    return_value={"independentlyAcceptedAcademicTasks":18,
                                  "fullAcademicTasksStillOpen":411,
                                  "pendingMcqDistractorScienceTasks":9,
                                  "completeAcademicProofGatesStillOpen":90,
                                  "fullAcademicActivityPASS":0,
                                  "publicationAuthorized":False})):
                if auto_run is None:
                    result=auto.advance_all_eligible_academic_actions(
                        repo=root,private=private,max_steps=max_steps)
                    return result,calls
                if auto_run=="twice":
                    first=auto.advance_all_eligible_academic_actions(
                        repo=root,private=private,max_steps=max_steps)
                    second=auto.advance_all_eligible_academic_actions(
                        repo=root,private=private,max_steps=max_steps)
                    return (first,second),calls
                return auto.advance_all_eligible_academic_actions(
                    repo=root,private=private,max_steps=max_steps),calls

    def test_all_four_missing_boundaries_automatically_advance_in_one_run(self):
        result,actions=self.case(previous_head=True)
        self.assertEqual(actions,["owner","audit","a3","a4_a6","a7_a9","a10_a12","a13_a15","a16_a18","a19_a21","a22_a24","a25_a27",*(
            f"a{i}" for i in range(28, 89) if i != 39)])
        self.assertEqual(result["academicProofTasksAccepted"],87)
        self.assertEqual(result["fullAcademicProofTasksStillOpen"],342)
        self.assertEqual(result["completeAcademicProofGatesStillOpen"],90)
        self.assertEqual(result["academicActivityPASS"],0)
        self.assertFalse(result["publicationAuthorized"])
        self.assertEqual(result["isolatedScientificProofs"], {"A39": auto._PROPERTIES_ISOLATION})
        self.assertEqual(result["isolatedTrilingualProofs"], {
            "MCQ01_PROMPT": auto._PROMPT_ISOLATION,
            "MCQ01_EXPLANATION": auto._MCQ01_EXPLANATION_ISOLATION,
            "MCQ04_PROMPT": auto._GLIDER_PROMPT_ISOLATION,
            "MCQ07_PROMPT": auto._MCQ07_PROMPT_ISOLATION,
            "INTERACTIVE03_EXPLANATION": auto._PROPERTIES_ISOLATION,
            "INTERACTIVE04_EXPLANATION": auto._CONTRAST_EXPLANATION_ISOLATION,
            "INTERACTIVE06_ANSWER_LOGIC": auto._SIGNED_RANKING_ANSWER_LOGIC_ISOLATION,
            "INTERACTIVE07_ANSWER_LOGIC": auto._MAGNITUDE_RANKING_ANSWER_LOGIC_ISOLATION,
            "INTERACTIVE09_ANSWER_LOGIC": auto._MECHANICS_MODELS_ANSWER_LOGIC_ISOLATION,
        })
        self.assertEqual(result["nextSafeDevelopmentFrontier"],
                         "INTERACTIVE09_MECHANICS_MODELS_HINTS_TRILINGUAL_MEANING_PROOF_PRODUCER_REQUIRED")

    def test_idempotent_restart_does_not_reissue_old_proofs(self):
        result,actions=self.case(auto_run="twice")
        self.assertEqual(actions,["audit","a3","a4_a6","a7_a9","a10_a12","a13_a15","a16_a18","a19_a21","a22_a24","a25_a27",*(
            f"a{i}" for i in range(28, 89) if i != 39)])
        first,second=result
        self.assertEqual(first["academicProofTasksAccepted"],87)
        self.assertEqual(second["academicProofTasksAccepted"],87)
        self.assertEqual(second["actionsExecuted"],[])

    def test_failed_exact_head_ci_stops_unsafe_admission(self):
        with self.assertRaisesRegex(ValueError,"EXACT_HEAD_HOSTED_CI"):
            self.case(failed_ci=True)

    def test_missing_original_academic_proof_stops_only_unsafe_acceptance(self):
        with self.assertRaisesRegex(ValueError,"ACTUAL_A3_SCIENTIFIC_PROOF_REQUIRED"):
            self.case(raise_a3=True)

    def test_bounded_steps_require_eventual_readback_not_false_success(self):
        with self.assertRaisesRegex(ValueError,"BOUNDED_ADVANCE_LIMIT"):
            self.case(previous_head=True,max_steps=2)

    def test_bad_batch_length_and_bool_rejected(self):
        for limit in (0,25,True,-2):
            with self.subTest(limit=limit),self.assertRaisesRegex(
                ValueError,"INVALID_BOUNDED"):
                self.case(max_steps=limit)
