import struct
import json
import os

def create_glb(output_path):
    # Geometry data for a folding arm awning
    # Roller (Box), Fabric (Plane), Arm 1 (Box), Arm 2 (Box)
    
    # Vertices (x, y, z)
    vertices = []
    indices = []
    
    def add_box(x1, y1, z1, x2, y2, z2, base_idx):
        v = [
            x1, y1, z1, x2, y1, z1, x1, y2, z1, x2, y2, z1,
            x1, y1, z2, x2, y1, z2, x1, y2, z2, x2, y2, z2
        ]
        i = [
            base_idx+0, base_idx+2, base_idx+1, base_idx+1, base_idx+2, base_idx+3,
            base_idx+4, base_idx+5, base_idx+6, base_idx+5, base_idx+7, base_idx+6,
            base_idx+0, base_idx+1, base_idx+4, base_idx+1, base_idx+5, base_idx+4,
            base_idx+2, base_idx+6, base_idx+3, base_idx+3, base_idx+6, base_idx+7,
            base_idx+0, base_idx+4, base_idx+2, base_idx+4, base_idx+6, base_idx+2,
            base_idx+1, base_idx+3, base_idx+5, base_idx+3, base_idx+7, base_idx+5
        ]
        return v, i

    # 1. Roller (0-7)
    v, i = add_box(-2.0, 1.1, -0.05, 2.0, 1.0, 0.05, 0)
    vertices.extend(v)
    indices.extend(i)
    
    # 2. Fabric (8-11) - Plane
    vertices.extend([-2.0, 1.05, 0.05, 2.0, 1.05, 0.05, -2.0, 0.5, 2.05, 2.0, 0.5, 2.05])
    indices.extend([8, 10, 9, 9, 10, 11])
    
    # 3. Arm Left (12-19)
    v, i = add_box(-1.85, 1.0, 0.05, -1.75, 0.6, 2.0, 12)
    vertices.extend(v)
    indices.extend(i)
    
    # 4. Arm Right (20-27)
    v, i = add_box(1.75, 1.0, 0.05, 1.85, 0.6, 2.0, 20)
    vertices.extend(v)
    indices.extend(i)

    # Convert to binary
    v_data = b"".join(struct.pack("f", v) for v in vertices)
    i_data = b"".join(struct.pack("H", i) for i in indices)
    
    v_data += b"\x00" * ((4 - len(v_data) % 4) % 4)
    i_data += b"\x00" * ((4 - len(i_data) % 4) % 4)
    
    gltf = {
        "asset": {"version": "2.0"},
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{
            "primitives": [{
                "attributes": {"POSITION": 0},
                "indices": 1,
                "material": 0
            }]
        }],
        "materials": [{"pbrMetallicRoughness": {"baseColorFactor": [1.0, 0.4, 0.0, 1.0]}}],
        "accessors": [
            {
                "bufferView": 0, "componentType": 5126, "count": len(vertices) // 3, "type": "VEC3",
                "max": [2.0, 1.1, 2.05], "min": [-2.0, 0.5, -0.05]
            },
            {
                "bufferView": 1, "componentType": 5123, "count": len(indices), "type": "SCALAR"
            }
        ],
        "bufferViews": [
            {"buffer": 0, "byteLength": len(v_data), "target": 34962},
            {"buffer": 0, "byteOffset": len(v_data), "byteLength": len(i_data), "target": 34963}
        ],
        "buffers": [{"byteLength": len(v_data) + len(i_data)}]
    }
    
    json_data = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_data += b" " * ((4 - len(json_data) % 4) % 4)
    
    header = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(json_data) + 8 + len(v_data) + len(i_data))
    chunk0 = struct.pack("<II", len(json_data), 0x4E4F534A)
    chunk1 = struct.pack("<II", len(v_data) + len(i_data), 0x004E4942)
    
    with open(output_path, "wb") as f:
        f.write(header)
        f.write(chunk0)
        f.write(json_data)
        f.write(chunk1)
        f.write(v_data)
        f.write(i_data)
    print(f"GLB created at {output_path}")

if __name__ == "__main__":
    create_glb("awning_procedural.glb")
