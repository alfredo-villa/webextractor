import os
import json

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

def load_configs():
    """Load all saved AI configurations."""
    if not os.path.exists(CONFIG_PATH):
        return []
    with open(CONFIG_PATH, "r") as f:
        try:
            return json.load(f)
        except Exception:
            return []

def save_config(provider, api_key, ai_model, label=None):
    """
    Save a new AI configuration.
    If a config with the same provider+model already exists, it will be overwritten.
    """
    configs = load_configs()
    label = label or f"{provider} - {ai_model}"
    # Remove any duplicate
    configs = [c for c in configs if not (c["provider"] == provider and c["ai_model"] == ai_model)]
    configs.append({
        "provider": provider,
        "api_key": api_key,
        "ai_model": ai_model,
        "label": label
    })
    with open(CONFIG_PATH, "w") as f:
        json.dump(configs, f, indent=2)

def get_config_by_label(label):
    """Return the AI config with the specified label."""
    configs = load_configs()
    for c in configs:
        if c["label"] == label:
            return c
    return None

def get_all_labels():
    """Return the list of labels of configured AIs."""
    return [c["label"] for c in load_configs()]

def reset_all_configs():
    """Delete all saved AI configurations (reset config.json to empty list)."""
    with open(CONFIG_PATH, "w") as f:
        json.dump([], f, indent=2)
