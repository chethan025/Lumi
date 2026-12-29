from openwakeword.model import Model
from openwakeword.train import train_model

train_model(
    positive_data_path="/mnt/MATRIX/Files/Projects/Personal Projects/AI/Agents/Lumi/training_dataset/wakeword/lumi/positive",
    negative_data_path="/mnt/MATRIX/Files/Projects/Personal Projects/AI/Agents/Lumi/training_dataset/wakeword/lumi/negative",
    output_path="models/wakeword/hey_lumi.onnx",
    wakeword_name="hey_lumi",
    n_samples=16000,
    chunk_duration=1.5,
    augmentation=True,
    epochs=10
)