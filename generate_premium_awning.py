import struct
import json
import math
import os

def create_premium_glb(output_path):
    print("Generating Premium Awning GLB...")
    
    # --- GEOMETRY HELPERS ---
    vertices = []
    normals = []
    uvs = []
    indices = []
    
    # Material indices: 0 = Frame (Silver), 1 = Fabric (Orange)
    # We will use primitive groups to assign materials.
    # Primitives: [ {attributes, indices, material: 0}, {attributes, indices, material: 1} ]
    # To keep it simple in one buffer, we'll store Frame geometry first, then Fabric geometry.
    
    frame_indices = []
    fabric_indices = []
    vertex_offset = 0

    def add_vertex(x, y, z, nx, ny, nz, u, v):
        vertices.extend([x, y, z])
        normals.extend([nx, ny, nz])
        uvs.extend([u, v])

    # 1. CYLINDER (for Roller, Tubes)
    def add_cylinder(r, h, x, y, z, rx, ry, rz, segments=32, target_indices=frame_indices):
        nonlocal vertex_offset
        start_idx = vertex_offset
        
        # Rotation Matrix helpers (simplified)
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)
        cz, sz = math.cos(rz), math.sin(rz)
        
        def rotate(vx, vy, vz):
            # Rotate X
            y1 = vy * cx - vz * sx
            z1 = vy * sx + vz * cx
            # Rotate Y
            x2 = vx * cy + z1 * sy
            z2 = -vx * sy + z1 * cy
            # Rotate Z
            x3 = x2 * cz - y1 * sz
            y3 = x2 * sz + y1 * cz
            return x3, y3, z2

        # Body
        for i in range(segments + 1):
            theta = (i / segments) * 2 * math.pi
            px, pz = r * math.cos(theta), r * math.sin(theta)
            
            # Normal
            nx, ny, nz = rotate(math.cos(theta), 0, math.sin(theta))
            
            # Top Vertex (y = h/2) used as local Y
            vx1, vy1, vz1 = rotate(px, h/2, pz)
            add_vertex(x + vx1, y + vy1, z + vz1, nx, ny, nz, i/segments, 0)
            
            # Bottom Vertex
            vx2, vy2, vz2 = rotate(px, -h/2, pz)
            add_vertex(x + vx2, y + vy2, z + vz2, nx, ny, nz, i/segments, 1)

        for i in range(segments):
            p1 = start_idx + i * 2
            p2 = start_idx + i * 2 + 1
            p3 = start_idx + (i + 1) * 2
            p4 = start_idx + (i + 1) * 2 + 1
            
            target_indices.extend([p1, p2, p3, p3, p2, p4])
            
        vertex_offset += (segments + 1) * 2

    # 2. BOX (for Bars, Arms)
    def add_box(w, h, d, x, y, z, rx, ry, rz, target_indices=frame_indices):
        nonlocal vertex_offset
        start_idx = vertex_offset
        
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)
        cz, sz = math.cos(rz), math.sin(rz)
        
        def rotate(vx, vy, vz):
            y1 = vy * cx - vz * sx
            z1 = vy * sx + vz * cx
            x2 = vx * cy + z1 * sy
            z2 = -vx * sy + z1 * cy
            x3 = x2 * cz - y1 * sz
            y3 = x2 * sz + y1 * cz
            return x3, y3, z2

        dx, dy, dz = w/2, h/2, d/2
        corners = [
            (-dx, dy, dz), (dx, dy, dz), (-dx, -dy, dz), (dx, -dy, dz), # Front
            (-dx, dy, -dz), (dx, dy, -dz), (-dx, -dy, -dz), (dx, -dy, -dz) # Back
        ]
        
        # 6 Faces, 4 verts each -> 24 verts to support sharp normals
        faces = [
            ([0, 2, 3, 1], (0, 0, 1)),   # Front
            ([5, 7, 6, 4], (0, 0, -1)),  # Back
            ([4, 6, 2, 0], (-1, 0, 0)),  # Left
            ([1, 3, 7, 5], (1, 0, 0)),   # Right
            ([4, 0, 1, 5], (0, 1, 0)),   # Top
            ([2, 6, 7, 3], (0, -1, 0))   # Bottom
        ]
        
        for v_idxs, (nx, ny, nz) in faces:
            rnx, rny, rnz = rotate(nx, ny, nz)
            base = vertex_offset
            for idx in v_idxs:
                vx, vy, vz = corners[idx]
                rvx, rvy, rvz = rotate(vx, vy, vz)
                add_vertex(x + rvx, y + rvy, z + rvz, rnx, rny, rnz, 0, 0)
            
            target_indices.extend([base, base+2, base+1, base+1, base+2, base+3])
            vertex_offset += 4

    # 3. FABRIC (Plane with sag)
    def add_fabric(w, h, x, y, z, angle_x, sag=0.0):
        nonlocal vertex_offset
        start_idx = vertex_offset
        
        segments_w = 40
        segments_h = 20
        
        cx, sx = math.cos(angle_x), math.sin(angle_x)
        
        for iy in range(segments_h + 1):
            v_pct = iy / segments_h
            # Local Z goes from 0 to h
            lz = v_pct * h
            # Sag calculation (parabola)
            lsag = math.sin(v_pct * math.pi) * sag
            
            # Rotate
            ly = -lz * math.sin(angle_x) - lsag
            lz_rot = lz * math.cos(angle_x)
            
            for ix in range(segments_w + 1):
                u_pct = ix / segments_w
                lx = (u_pct - 0.5) * w
                
                add_vertex(x + lx, y + ly, z + lz_rot, 0, 1, 0, u_pct * 4, v_pct * 2) # Tiling UVs
                
        for iy in range(segments_h):
            for ix in range(segments_w):
                a = start_idx + iy * (segments_w + 1) + ix
                b = start_idx + iy * (segments_w + 1) + (ix + 1)
                c = start_idx + (iy + 1) * (segments_w + 1) + ix
                d = start_idx + (iy + 1) * (segments_w + 1) + (ix + 1)
                fabric_indices.extend([a, c, b, b, c, d])
        
        vertex_offset += (segments_w + 1) * (segments_h + 1)

    # 4. VALANCE (Wavy bottom)
    def add_valance(w, h, x, y, z):
        nonlocal vertex_offset
        start_idx = vertex_offset
        segments = 60
        
        for i in range(segments + 1):
            u = i / segments
            lx = (u - 0.5) * w
            
            # Top Vertex
            add_vertex(x + lx, y, z, 0, 0, 1, u * 4, 0)
            
            # Bottom Vertex (Sine wave)
            wave = math.sin(u * math.pi * 12) * 0.05
            add_vertex(x + lx, y - h + wave, z, 0, 0, 1, u * 4, 1)
            
        for i in range(segments):
            p1 = start_idx + i * 2
            p2 = start_idx + i * 2 + 1
            p3 = start_idx + (i + 1) * 2
            p4 = start_idx + (i + 1) * 2 + 1
            fabric_indices.extend([p1, p2, p3, p3, p2, p4])
            
        vertex_offset += (segments + 1) * 2

    # --- BUILD SCENE ---
    
    # 1. Back Structure
    add_box(4.2, 0.08, 0.08, 0, 0.1, -0.1, 0, 0, 0) # Torsion Bar
    add_cylinder(0.05, 4.25, 0, 0.2, 0, 0, 0, math.pi/2, frame_indices) # Roller
    
    # 2. Front Bar (Capsule-like)
    add_cylinder(0.06, 4.2, 0, -0.6, 1.8, 0, 0, math.pi/2, frame_indices)
    
    # 3. Arms (Left & Right)
    for side in [-1, 1]:
        off = side * 1.7
        # Shoulder
        add_box(0.1, 0.15, 0.15, off, 0.1, -0.05, 0, 0, 0)
        # Upper Arm
        add_box(0.08, 1.0, 0.06, off, -0.05 + (-0.5 * 0.2), 0.45, -1.4, 0, side * 0.1) # Rotated X
        # Lower Arm
        add_box(0.06, 1.0, 0.04, off + (side * 0.1), -0.35 + (-0.5 * 0.1), 1.35, -1.5, 0, side * -0.05)
        # Elbow Joint
        add_cylinder(0.07, 0.1, off + (side * 0.05), -0.15, 0.95, math.pi/2, 0, 0, 16, frame_indices)

    # 4. Fabric
    # Angle calculation: 0 to 1.8 z, 0.2 to -0.6 y -> dy = -0.8, dz = 1.8
    # Angle = atan(0.8/1.8) = 0.418 rad
    add_fabric(4.1, 1.95, 0, 0.2, 0, 0.418, sag=0.05)
    
    # 5. Valance
    add_valance(4.1, 0.25, 0, -0.6, 1.8)

    # --- EXPORT TO GLB ---
    print(f"Total Vertices: {len(vertices)//3}, Indices: {len(frame_indices) + len(fabric_indices)}")
    
    # Buffers
    # 0: Vertices (f)
    # 1: Normals (f)
    # 2: UVs (f)
    # 3: Frame Indices (H)
    # 4: Fabric Indices (H)
    
    def pack_float_array(arr):
        return b"".join(struct.pack("f", x) for x in arr)
        
    def pack_ushort_array(arr):
        return b"".join(struct.pack("H", x) for x in arr)
        
    bin_vertices = pack_float_array(vertices)
    bin_normals = pack_float_array(normals)
    bin_uvs = pack_float_array(uvs)
    bin_frame_ind = pack_ushort_array(frame_indices)
    bin_fabric_ind = pack_ushort_array(fabric_indices)
    
    # Alignment padding
    def pad_bytes(b):
        padding = (4 - len(b) % 4) % 4
        return b + b"\x00" * padding
        
    bin_body = pad_bytes(bin_vertices) + pad_bytes(bin_normals) + pad_bytes(bin_uvs) + pad_bytes(bin_frame_ind) + pad_bytes(bin_fabric_ind)
    
    # Offsets
    off_v = 0
    len_v = len(bin_vertices)
    off_n = len(pad_bytes(bin_vertices))
    len_n = len(bin_normals)
    off_u = off_n + len(pad_bytes(bin_normals))
    len_u = len(bin_uvs)
    off_i1 = off_u + len(pad_bytes(bin_uvs))
    len_i1 = len(bin_frame_ind)
    off_i2 = off_i1 + len(pad_bytes(bin_frame_ind))
    len_i2 = len(bin_fabric_ind)
    
    # GLTF JSON
    gltf = {
        "asset": {"version": "2.0", "generator": "NanoBanana 3D Engine"},
        "scenes": [{"nodes": [0]}],
        "nodes": [{"children": [1, 2], "name": "AwningRoot"}], # 1=Frame, 2=Fabric
        "meshes": [
            { "name": "AwningFrame", "primitives": [{ "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0 }] },
            { "name": "AwningFabric", "primitives": [{ "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 4, "material": 1 }] }
        ],
        "nodes": [
            {"name": "Root", "children": [1, 2]},
            {"name": "Frame", "mesh": 0},
            {"name": "Fabric", "mesh": 1}
        ],
        "materials": [
            { "name": "FrameMat", "pbrMetallicRoughness": { "baseColorFactor": [0.8, 0.8, 0.8, 1.0], "metallicFactor": 0.6, "roughnessFactor": 0.3 } },
            { "name": "FabricMat", "pbrMetallicRoughness": { "baseColorFactor": [1.0, 0.43, 0.0, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.9 }, "doubleSided": True }
        ],
        "accessors": [
            { "bufferView": 0, "componentType": 5126, "count": len(vertices)//3, "type": "VEC3", "max": [max(vertices[0::3]), max(vertices[1::3]), max(vertices[2::3])], "min": [min(vertices[0::3]), min(vertices[1::3]), min(vertices[2::3])] },
            { "bufferView": 1, "componentType": 5126, "count": len(normals)//3, "type": "VEC3" },
            { "bufferView": 2, "componentType": 5126, "count": len(uvs)//2, "type": "VEC2" },
            { "bufferView": 3, "componentType": 5123, "count": len(frame_indices), "type": "SCALAR" },
            { "bufferView": 4, "componentType": 5123, "count": len(fabric_indices), "type": "SCALAR" }
        ],
        "bufferViews": [
            { "buffer": 0, "byteOffset": off_v, "byteLength": len_v, "target": 34962 },
            { "buffer": 0, "byteOffset": off_n, "byteLength": len_n, "target": 34962 },
            { "buffer": 0, "byteOffset": off_u, "byteLength": len_u, "target": 34962 },
            { "buffer": 0, "byteOffset": off_i1, "byteLength": len_i1, "target": 34963 },
            { "buffer": 0, "byteOffset": off_i2, "byteLength": len_i2, "target": 34963 }
        ],
        "buffers": [{ "byteLength": len(bin_body) }]
    }
    
    json_bytes = json.dumps(gltf).encode("utf-8")
    json_bytes += b" " * ((4 - len(json_bytes) % 4) % 4)
    
    header = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(json_bytes) + 8 + len(bin_body))
    chunk0 = struct.pack("<II", len(json_bytes), 0x4E4F534A)
    chunk1 = struct.pack("<II", len(bin_body), 0x004E4942)
    
    with open(output_path, "wb") as f:
        f.write(header)
        f.write(chunk0)
        f.write(json_bytes)
        f.write(chunk1)
        f.write(bin_body)
    
    print(f"Success! Saved to {output_path}")

if __name__ == "__main__":
    create_premium_glb("c:/Users/이한나/.gemini/어닝메이커/web_demo/assets/models/awning.glb")
