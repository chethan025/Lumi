"""Convert Kitten's packed weights, which only CPUs can read, to Q4_0, which GPUs can.

    python convert.py KITTEN_SOURCE PACKED.gguf OUTPUT.gguf

Nothing is lost: it stops if any weight can't be stored exactly.
"""
import os
import sys

import numpy as np

source, packed, output = sys.argv[1:4]
sys.path.insert(0, os.path.join(source, "gguf-py"))
import gguf
from gguf import GGMLQuantizationType, GGUFValueType, LlamaFileType

PACKED = GGMLQuantizationType.TQ2_1


def to_q4_0(tensor):
    """Each block of 32 weights becomes one scale and 32 four-bit numbers."""
    weights = gguf.quants.dequantize(tensor.data, tensor.tensor_type)
    blocks = weights.reshape(-1, 32).astype(np.float32)
    scale = np.abs(blocks).max(1, keepdims=True).astype(np.float16)
    signs = np.sign(blocks).astype(np.int8)
    if not np.array_equal(signs * scale.astype(np.float32), blocks):
        sys.exit(f"{tensor.name} can't be converted without loss")
    codes = (signs + 8).astype(np.uint8)
    data = np.concatenate([scale.view(np.uint8), codes[:, :16] | (codes[:, 16:] << 4)], axis=1)
    return data.reshape(q4_0_shape(tensor))

def q4_0_shape(tensor):
    *rows, columns = [int(size) for size in reversed(tensor.shape)]
    return (*rows, columns // 32 * 18)


reader = gguf.GGUFReader(packed)
writer = gguf.GGUFWriter(output + ".part", reader.fields["general.architecture"].contents())

for name, field in reader.fields.items():
    if name.startswith("GGUF.") or name == "general.architecture":
        continue
    value = int(LlamaFileType.MOSTLY_Q4_0) if name == "general.file_type" else field.contents()
    is_array = field.types[0] == GGUFValueType.ARRAY
    writer.add_key_value(name, value, field.types[0], field.types[-1] if is_array else None)

for tensor in reader.tensors:
    if tensor.tensor_type == PACKED:
        shape = q4_0_shape(tensor)
        writer.add_tensor_info(tensor.name, shape, np.dtype(np.uint8), int(np.prod(shape)),
                               raw_dtype=GGMLQuantizationType.Q4_0)
    else:
        writer.add_tensor_info(tensor.name, tensor.data.shape, tensor.data.dtype, tensor.data.nbytes,
                               raw_dtype=tensor.tensor_type)

writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_ti_data_to_file()
for tensor in reader.tensors:
    writer.write_tensor_data(to_q4_0(tensor) if tensor.tensor_type == PACKED else tensor.data)
writer.close()
os.replace(output + ".part", output)
print("Saved", output)
