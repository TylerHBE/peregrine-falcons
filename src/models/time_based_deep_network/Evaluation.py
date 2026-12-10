from .Preparation import Preparation
from src.EvaluationModule import EvaluationModule
from .Train import Training

from typing import Optional

class Evaluation(EvaluationModule):
    def __init__(self, name: str, species_name: Optional[str] = None):
        super().__init__(name, species_name)
        self.prep = Preparation(name=name, species_name=species_name)
        self.training_module = Training(name=name, prep=self.prep, species_name=species_name)

if __name__ == "__main__":
    evaluation = Evaluation(name="time_based_hashmap_deep_network", species_name="Antigone canadensis")
    evaluation.test_model(rebuild=False, verbose=True, early_stopping=True)