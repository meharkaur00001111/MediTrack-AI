def explain(pipe, frame, top_n=5):
    """Return per-row feature attributions via SHAP where supported, else model coefficients."""
    try:
        import shap
        transformed = pipe.named_steps["preprocess"].transform(frame)
        model = pipe.named_steps["model"]
        if hasattr(model, "feature_importances_"):
            explainer = shap.TreeExplainer(model, feature_perturbation="tree_path_dependent")
        else:
            explainer = shap.Explainer(model, transformed)
        values = explainer(transformed[:1])
        return list(zip(pipe.named_steps["preprocess"].get_feature_names_out(), values.values[0].tolist()))
    except Exception:
        model = pipe.named_steps["model"]
        names = pipe.named_steps["preprocess"].get_feature_names_out()
        weights = getattr(model, "coef_", None)
        if weights is not None:
            return sorted(zip(names, weights[0].tolist()), key=lambda x: abs(x[1]), reverse=True)[:top_n]
        return []
