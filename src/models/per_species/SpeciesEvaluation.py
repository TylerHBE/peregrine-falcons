"""
    SpeciesEvaluation.py

    This module contains the `SpeciesEvaluation` class for a model that evaluates the performance of a specific species
    population distribution prediction based on time. The class inherits from the `EvaluationModule`
    abstract base class-> it also adds some initial required parameters to the constructor.
"""

from src.EvaluationModule import EvaluationModule

class SpeciesEvaluation(EvaluationModule):
    def __init__(self, name: str, species_name: str = None):
        super().__init__(name)
        if species_name is None:
            raise ValueError("species_name must be provided for SpeciesEvaluation.")
        self.species_name = species_name