from Train import Training

model = Training("PeregrineFalconModel", "Peregrine Falcon")
model.train_save_model(verbose=True, early_stopping=True)