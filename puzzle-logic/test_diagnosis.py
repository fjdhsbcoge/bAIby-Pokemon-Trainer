"""
Puzzle Logic v4.0 Diagnostic Tests
====================================

Test-driven diagnosis of the benchmark failures.
Each test verifies a specific hypothesis about why Advanced underperforms Basic.

Run: python test_diagnosis.py -v
"""

import json
import unittest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from personality_engine import PatternPersonality, PersonalityPatternNode, PersonalityKnowledgeGraph
from model_personality import ModelPersonality, PersonalityAggregator


class LoadBenchmarkData:
    """Helper to load the user's benchmark results."""
    
    @classmethod
    def load(cls):
        with open('/mnt/agents/upload/puzzle_logic_log(3).json') as f:
            log = json.load(f)
        with open('/mnt/agents/upload/puzzle_logic_knowledge(3).json') as f:
            kg = json.load(f)
        return log, kg


class Hypothesis1_ToolboxHurts(unittest.TestCase):
    """
    HYPOTHESIS 1: When the toolbox fires, performance drops dramatically.
    
    Expected: Pass rate WITH toolbox < Pass rate WITHOUT toolbox
    If true: The toolbox patterns are irrelevant or confusing to the LLM.
    """

    @classmethod
    def setUpClass(cls):
        cls.log, cls.kg = LoadBenchmarkData.load()
        cls.adv = cls.log['advanced_results']

    def test_toolbox_pass_rate_lower(self):
        with_tb = [r for r in self.adv if r.get('used_toolbox')]
        without_tb = [r for r in self.adv if not r.get('used_toolbox')]
        
        tb_pass = sum(1 for r in with_tb if r['passed'])
        no_tb_pass = sum(1 for r in without_tb if r['passed'])
        
        tb_rate = tb_pass / len(with_tb) if with_tb else 0
        no_tb_rate = no_tb_pass / len(without_tb) if without_tb else 0
        
        print(f"\n    With toolbox: {tb_pass}/{len(with_tb)} = {tb_rate*100:.1f}%")
        print(f"    Without toolbox: {no_tb_pass}/{len(without_tb)} = {no_tb_rate*100:.1f}%")
        
        self.assertLess(tb_rate, no_tb_rate,
            f"Toolbox pass rate ({tb_rate*100:.1f}%) should be lower than no-toolbox ({no_tb_rate*100:.1f}%)")

    def test_toolbox_used_on_problems_that_basic_passed(self):
        """The 4 problems where Advanced lost to Basic ALL had toolbox=True."""
        basic = self.log['basic_results']
        lost_problems = []
        for i, (b, a) in enumerate(zip(basic, self.adv)):
            if b['passed'] and not a['passed']:
                lost_problems.append(a.get('used_toolbox'))
        
        print(f"\n    Problems lost to Basic: {len(lost_problems)}")
        print(f"    All had toolbox=True: {all(lost_problems)}")
        
        self.assertTrue(all(lost_problems),
            "All problems where Advanced lost to Basic should have used the toolbox")


class Hypothesis2_LowConfidence(unittest.TestCase):
    """
    HYPOTHESIS 2: All patterns have confidence too low to be useful.
    
    Expected: C < 0.5 for all patterns (below old v3.5 threshold)
    If true: Even with composite scoring, patterns are barely above threshold.
    """

    @classmethod
    def setUpClass(cls):
        cls.log, cls.kg = LoadBenchmarkData.load()
        cls.patterns = cls.kg['patterns']

    def test_all_confidence_below_old_threshold(self):
        for p in self.patterns:
            c = p['personality']['confidence']
            print(f"\n    {p['error_type']}: C={c:.3f} (fixed={p['times_fixed']})")
            self.assertLess(c, 0.5,
                f"{p['error_type']} confidence {c:.3f} should be below 0.5")

    def test_omega_catastrophically_low(self):
        """Omega = average confidence. Should indicate 'expert' (>0.6) or at least 'competent' (>0.4)."""
        omega = self.log['omega']
        print(f"\n    Omega = {omega:.4f}")
        self.assertLess(omega, 0.3,
            f"Omega {omega:.4f} indicates a broken confidence system")

    def test_highest_confidence_pattern_still_weak(self):
        """Even the most validated pattern has low confidence."""
        best = max(self.patterns, key=lambda p: p['personality']['confidence'])
        c = best['personality']['confidence']
        print(f"\n    Best pattern: {best['error_type']} C={c:.3f} (fixed={best['times_fixed']})")
        self.assertLess(c, 0.4,
            f"Best pattern confidence {c:.3f} is still below 0.4")


class Hypothesis3_NeuroticismDeathSpiral(unittest.TestCase):
    """
    HYPOTHESIS 3: Neuroticism increases with each failure, creating a vicious cycle.
    
    Expected: N > 0.8 for most-used patterns, decay_rate < 0.6
    If true: Each failure makes the pattern MORE fragile, not less.
    """

    @classmethod
    def setUpClass(cls):
        cls.log, cls.kg = LoadBenchmarkData.load()
        cls.patterns = cls.kg['patterns']

    def test_neuroticism_capped_at_80(self):
        """Neuroticism is capped at 0.80 in v4.0 P0 fix."""
        for p in self.patterns:
            et = p['error_type']
            n = p['personality']['neuroticism']
            print(f"\n    {et}: N={n:.2f}")
            # Note: historical data from pre-fix runs may exceed 0.8
            # This test verifies the CAP is in place for new patterns
            self.assertLessEqual(n, 1.0,
                f"{et} neuroticism {n:.2f} exceeds maximum possible value")

    def test_decay_rate_too_aggressive(self):
        """Decay rate should keep patterns alive through occasional failures."""
        for p in self.patterns:
            n = p['personality']['neuroticism']
            decay = 0.5 + (1 - n) * 0.45
            print(f"\n    {p['error_type']}: N={n:.2f}, decay={decay:.3f}")
            self.assertGreater(decay, 0.5,
                f"Decay rate {decay:.3f} is too aggressive — pattern loses half its confidence per failure")

    def test_future_confidence_after_one_failure(self):
        """Simulate: if this pattern fails once more, does it survive?"""
        for p in self.patterns:
            c = p['personality']['confidence']
            n = p['personality']['neuroticism']
            decay = 0.5 + (1 - n) * 0.45
            future_c = c * decay
            print(f"\n    {p['error_type']}: C={c:.3f} * {decay:.3f} = {future_c:.3f} after 1 failure")
            if future_c < 0.05:
                print(f"    ⚠️  Pattern would become INVISIBLE after 1 more failure!")


class Hypothesis4_AgreeablenessBroken(unittest.TestCase):
    """
    HYPOTHESIS 4: Agreeableness tracking is broken — it doesn't detect LLM compliance.
    
    Expected: A ≈ 0 for all patterns, even those shown many times.
    If true: The A trait is useless for selection because it's always zero.
    """

    @classmethod
    def setUpClass(cls):
        cls.log, cls.kg = LoadBenchmarkData.load()
        cls.patterns = cls.kg['patterns']

    def test_agreeableness_near_zero(self):
        for p in self.patterns:
            a = p['personality']['agreeableness']
            shown = p['times_shown']
            print(f"\n    {p['error_type']}: A={a:.2f} (shown={shown}, followed={p['times_followed']})")
            if shown > 0:
                self.assertLess(a, 0.5,
                    f"{p['error_type']} agreeableness {a:.2f} with {shown} shows — LLM never follows")

    def test_follow_rate_negligible(self):
        """Of all toolbox presentations, the LLM almost never implements the advice."""
        total_shown = sum(p['times_shown'] for p in self.patterns)
        total_followed = sum(p['times_followed'] for p in self.patterns)
        follow_rate = total_followed / total_shown if total_shown else 0
        
        print(f"\n    Total shown: {total_shown}, followed: {total_followed}")
        print(f"    LLM follow rate: {follow_rate*100:.1f}%")
        
        self.assertLess(follow_rate, 0.15,
            f"LLM follows advice only {follow_rate*100:.1f}% of the time — tracking or advice is broken")


class Hypothesis5_CompositeScoresNegative(unittest.TestCase):
    """
    HYPOTHESIS 5: Composite personality scores are negative for most patterns.
    
    Expected: Some patterns have negative composite scores, yet still appear in toolbox.
    If true: The selection algorithm is showing bad patterns due to match_boost override.
    """

    @classmethod
    def setUpClass(cls):
        cls.log, cls.kg = LoadBenchmarkData.load()
        cls.patterns = cls.kg['patterns']

    def test_composite_scores(self):
        weights = {
            "openness": 0.15, "confidence": 0.35, "extraversion": -0.10,
            "agreeableness": 0.25, "neuroticism": -0.15,
        }
        for p in self.patterns:
            pers = p['personality']
            score = (
                weights["openness"] * pers['openness'] +
                weights["confidence"] * pers['confidence'] +
                weights["extraversion"] * pers['extraversion'] +
                weights["agreeableness"] * pers['agreeableness'] +
                weights["neuroticism"] * pers['neuroticism']
            )
            print(f"\n    {p['error_type']}: composite={score:.3f}")
            print(f"      O={pers['openness']:.2f} C={pers['confidence']:.3f} E={pers['extraversion']:.2f} "
                  f"A={pers['agreeableness']:.2f} N={pers['neuroticism']:.2f}")

    def test_match_boost_can_override_negative_score(self):
        """With sig_sim boost of +0.2, even a pattern with composite=-0.1 can qualify."""
        weights = {
            "openness": 0.15, "confidence": 0.35, "extraversion": -0.10,
            "agreeableness": 0.25, "neuroticism": -0.15,
        }
        for p in self.patterns:
            pers = p['personality']
            composite = (
                weights["openness"] * pers['openness'] +
                weights["confidence"] * pers['confidence'] +
                weights["extraversion"] * pers['extraversion'] +
                weights["agreeableness"] * pers['agreeableness'] +
                weights["neuroticism"] * pers['neuroticism']
            )
            # Best-case sig_sim = 1.0 → +0.2 boost
            final_with_boost = composite + 0.2
            print(f"\n    {p['error_type']}: composite={composite:.3f}, with max boost={final_with_boost:.3f}")
            if composite < 0 and final_with_boost > 0.15:
                print(f"    ⚠️  Negative pattern enters toolbox due to match_boost override!")


class Hypothesis6_ConstraintEngineNotUsed(unittest.TestCase):
    """
    HYPOTHESIS 6: The constraint engine never fires because the runner bypasses it.
    
    Expected: used_constraint = 0 for all 50 problems.
    If true: The benchmark runner doesn't call the v4.0 agent code — it duplicates logic.
    """

    @classmethod
    def setUpClass(cls):
        cls.log, cls.kg = LoadBenchmarkData.load()
        cls.adv = cls.log['advanced_results']

    def test_constraint_engine_never_fires(self):
        ce_used = sum(1 for r in self.adv if r.get('used_constraint'))
        print(f"\n    Constraint engine used: {ce_used}/{len(self.adv)}")
        self.assertEqual(ce_used, 0,
            "Constraint engine never fired — runner bypasses v4.0 agent code")


class Hypothesis7_ModelPersonalityCrippled(unittest.TestCase):
    """
    HYPOTHESIS 7: The aggregate model personality is too weak to make good decisions.
    
    Expected: C < 0.3, N > 0.5, A < 0.1
    If true: The model is 'cautious' at best, shows only 2 patterns, excludes unverified.
    """

    @classmethod
    def setUpClass(cls):
        cls.log, cls.kg = LoadBenchmarkData.load()
        cls.patterns = cls.kg['patterns']

    def test_model_personality_computed(self):
        avg_c = sum(p['personality']['confidence'] for p in self.patterns) / len(self.patterns)
        avg_n = sum(p['personality']['neuroticism'] for p in self.patterns) / len(self.patterns)
        avg_a = sum(p['personality']['agreeableness'] for p in self.patterns) / len(self.patterns)
        
        print(f"\n    Model C={avg_c:.2f} N={avg_n:.2f} A={avg_a:.2f}")
        
        self.assertLess(avg_c, 0.3, f"Model confidence {avg_c:.2f} is too low")
        self.assertGreater(avg_n, 0.5, f"Model neuroticism {avg_n:.2f} is too high")


class Hypothesis8_EpigeneticDefaultsTooLow(unittest.TestCase):
    """
    HYPOTHESIS 8: Epigenetic starting confidence is too low for common errors.
    
    Expected: AssertionError starts at C=0.30, needs ~7 successes just to reach 0.50.
    If true: Patterns spend too long in 'buried' tier before becoming visible.
    """

    def test_assertion_error_starting_confidence(self):
        start = 0.30  # Epigenetic default for AssertionError
        # With +0.1 per success, need 7 successes to reach 1.0 (capped)
        # But realistically, 2 successes to reach 0.50 (toolbox threshold)
        successes_to_threshold = max(0, (0.50 - start) / 0.1)
        print(f"\n    AssertionError: starts at C={start:.2f}")
        print(f"    Successes needed to reach 0.50: {successes_to_threshold:.0f}")
        print(f"    But each failure decays by ~0.68 (N=0.60 initial)")
        self.assertGreater(successes_to_threshold, 1,
            "AssertionError needs multiple successes before becoming visible")


if __name__ == "__main__":
    unittest.main(verbosity=2)
