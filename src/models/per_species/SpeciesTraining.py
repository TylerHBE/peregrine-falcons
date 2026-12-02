"""
    SpeciesTraining.py

    This module contains the `SpeciesTraining` class for a model that predicts a specific species
    population distribution based on time. The class inherits from the `TrainingModule`
    abstract base class-> it also adds some initial required parameters to the constructor.
"""

from TrainingModule import TrainingModule
from SpeciesPreparation import SpeciesPreparation

class SpeciesTraining(TrainingModule):
    def __init__(self, name: str, prep: SpeciesPreparation, species_name: str):
        super().__init__(name, prep)
        self.species_name = species_name
