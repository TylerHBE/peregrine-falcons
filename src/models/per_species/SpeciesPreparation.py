"""
    SpeciesPreparation.py

    This module contains the `SpeciesPreparation` class for a model that predicts a specific species
    population distribution based on time. The class inherits from the `PreparationModule`
    abstract base class-> it also adds some initial required parameters to the constructor.
"""

from PreparationModule import PreparationModule

class SpeciesPreparation(PreparationModule):
    def __init__(self, name: str, species_name: str):
        super().__init__(name)
        self.species_name = species_name