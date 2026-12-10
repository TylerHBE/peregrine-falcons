from .Preparation import Preparation
from ..SpeciesEvaluation import SpeciesEvaluation
from .Train import Training

class Evaluation(SpeciesEvaluation):
    def __init__(self, name: str, species_name: str = None):
        super().__init__(name=name, species_name=species_name)
        if species_name is None:
            raise ValueError("species_name must be provided for SpeciesEvaluation.")
        self.prep = Preparation(name=name, species_name=species_name)
        self.training_module = Training(name=name, prep=self.prep, species_name=species_name)

    def test_model(
        self,
        rebuild: bool = False,
        verbose: bool = True,
        early_stopping: bool = False,
        return_df: bool = False,
        visualize: bool = False,
    ) -> None:
        super().test_model(
            rebuild=rebuild,
            verbose=verbose,
            early_stopping=early_stopping,
            return_df=return_df,
            visualize=visualize,
        )

if __name__ == "__main__":
    evaluation = Evaluation(name="time_based_hashmap_deep_network", species_name="Antigone canadensis")
    evaluation.test_model(rebuild=False, verbose=True, early_stopping=True)