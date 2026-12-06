"""
    SpeciesPreparation.py

    This module contains the `SpeciesPreparation` class for a model that predicts a specific species
    population distribution based on time. The class inherits from the `PreparationModule`
    abstract base class-> it also adds some initial required parameters to the constructor.
"""

from src.PreparationModule import PreparationModule

class SpeciesPreparation(PreparationModule):
    def __init__(self, name: str, species_name: str = None):
        super().__init__(name)
        if species_name is None:
            raise ValueError("species_name must be provided for SpeciesPreparation.")
        self.species_name = species_name