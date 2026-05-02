Place ML model artifacts for backend runtime here.

Required file for inference:
- `trained_models.pkl`

Expected default paths:
- Local backend run: `./ml/trained_models.pkl`
- Docker backend run: `/app/ml/trained_models.pkl`

If your trained model currently lives in `SeaGrow_Regression_Analysis 2/trained_models.pkl`,
copy it into this folder before running backend inference.
