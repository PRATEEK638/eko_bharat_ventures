from claws.research.claw import ResearchClaw
from claws.support.claw import SupportClassificationClaw
from claws.metro.claw import MetroSupportClaw
from claws.evaluation.claw import ModelEvaluationClaw

CLAW_REGISTRY = {
    "research": ResearchClaw,
    "support": SupportClassificationClaw,
    "metro": MetroSupportClaw,
    "evaluation": ModelEvaluationClaw,
}
