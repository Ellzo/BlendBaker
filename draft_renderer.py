import bpy
from pathlib import Path

class Renderer:
    def __init__(self, config):
        self.config = config
    
    def bake_material_channels(self, material_name, bake_size=4096, channels=None):
        """Bake procedural materials (including grout) into multiple PBR texture channels for GLTF export
        
        Args:
            material_name: Name of the material to bake
            bake_size: Resolution of baked textures (default 4096)
            channels: Dict of channels to bake {diffuse, roughness, normal, ambient_occlusion}
        
        Returns:
            Dict of baked images {channel_name: image} or None if failed
        """
        if channels is None:
            channels = {'diffuse': True, 'roughness': False, 'normal': False, 'ambient_occlusion': False}
        
        mat = bpy.data.materials.get(material_name)
        if not mat or not mat.use_nodes:
            return None
        
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        
        # Find the principled BSDF
        principled = nodes.get("Principled BSDF")
        if not principled:
            return None
        
        # Find objects using this material
        bake_objects = [obj for obj in bpy.data.objects 
                       if obj.type == 'MESH' and 
                       any(slot.material and slot.material.name == mat.name 
                           for slot in obj.material_slots)]
        
        if not bake_objects:
            print("  ⚠️  No objects found with this material")
            return None
        
        # Ensure objects have UV maps
        for obj in bake_objects:
            if not obj.data.uv_layers:
                print(f"  ⚠️  Object {obj.name} has no UV map, skipping bake")
                return None
        
        # Store original settings before we start baking
        original_engine = bpy.context.scene.render.engine
        original_samples = bpy.context.scene.cycles.samples
        
        # Set render engine to Cycles for baking
        bpy.context.scene.render.engine = 'CYCLES'
        bpy.context.scene.cycles.samples = 16  # Higher samples for better quality
        
        # Store mapping settings for later restoration
        mapping = nodes.get("Mapping")
        base_color_node = nodes.get("BaseColor")
        uv_node = nodes.get("UV Map") or nodes.get("Texture Coordinate")
        
        mapping_scale = None
        mapping_location = None
        mapping_rotation = None
        if mapping:
            mapping_scale = mapping.inputs["Scale"].default_value[:]
            mapping_location = mapping.inputs["Location"].default_value[:]
            mapping_rotation = mapping.inputs["Rotation"].default_value[:]
        
        # Select objects for baking (common for all channels)
        bpy.ops.object.select_all(action='DESELECT')
        for obj in bake_objects:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = bake_objects[0]
        
        baked_images = {}
        
        try:
            # Bake each requested channel
            if channels.get('diffuse', False):
                print(f"  🎨 Baking diffuse channel...")
                diffuse_img = self._bake_single_channel(
                    material_name, bake_size, 'DIFFUSE', 'diffuse', nodes
                )
                if diffuse_img:
                    baked_images['diffuse'] = diffuse_img
                    print(f"  ✅ Diffuse baked")
            
            if channels.get('roughness', False):
                print(f"  ✨ Baking roughness channel...")
                roughness_img = self._bake_single_channel(
                    material_name, bake_size, 'ROUGHNESS', 'roughness', nodes
                )
                if roughness_img:
                    baked_images['roughness'] = roughness_img
                    print(f"  ✅ Roughness baked")
            
            if channels.get('normal', False):
                print(f"  🔷 Baking normal channel...")
                normal_img = self._bake_single_channel(
                    material_name, bake_size, 'NORMAL', 'normal', nodes, is_normal=True
                )
                if normal_img:
                    baked_images['normal'] = normal_img
                    print(f"  ✅ Normal baked")
            
            if channels.get('ambient_occlusion', False):
                print(f"  🌑 Baking ambient occlusion channel...")
                ao_img = self._bake_single_channel(
                    material_name, bake_size, 'AO', 'ao', nodes
                )
                if ao_img:
                    baked_images['ambient_occlusion'] = ao_img
                    print(f"  ✅ Ambient occlusion baked")
            
            # NEW: Bake light map (combined lighting without base color)
            # This allows users to swap tile textures in the frontend
            if channels.get('light_map', False):
                print(f"  💡 Baking light map (lighting without color)...")
                light_map_img = self._bake_light_map(
                    material_name, bake_size, nodes
                )
                if light_map_img:
                    baked_images['light_map'] = light_map_img
                    print(f"  ✅ Light map baked")
            
            if not baked_images:
                print(f"  ❌ No channels were baked successfully")
                return None
            
            print(f"  🎉 Successfully baked {len(baked_images)} channel(s)")
            
            # Now rebuild the material with baked textures
            self._setup_pbr_material_from_bakes(
                mat, nodes, links, baked_images, 
                mapping, uv_node, principled,
                mapping_scale, mapping_location, mapping_rotation
            )
            
            return baked_images
            
        except Exception as e:
            print(f"  ❌ Multi-channel baking failed: {e}")
            import traceback
            traceback.print_exc()
            # Clean up any created images
            for img in baked_images.values():
                if img and img.name in bpy.data.images:
                    bpy.data.images.remove(img)
            return None
        finally:
            # Restore original settings
            bpy.context.scene.render.engine = original_engine
            bpy.context.scene.cycles.samples = original_samples
    
    def _bake_single_channel(self, material_name, bake_size, bake_type, channel_name, nodes, is_normal=False):
        """Bake a single texture channel"""
        mat = bpy.data.materials.get(material_name)
        
        # Create image for this channel
        # Normal maps need special handling (use float/linear)
        use_float = is_normal
        img = bpy.data.images.new(
            name=f"{material_name}_{channel_name}",
            width=bake_size,
            height=bake_size,
            alpha=False,
            float_buffer=use_float
        )
        
        # Set correct color space
        if is_normal:
            img.colorspace_settings.name = 'Non-Color'
        elif channel_name in ['roughness', 'ao', 'metallic']:
            img.colorspace_settings.name = 'Non-Color'
        else:
            img.colorspace_settings.name = 'sRGB'
        
        # Create temporary image texture node for this bake
        bake_node = nodes.new(type="ShaderNodeTexImage")
        bake_node.name = f"Bake_Target_{channel_name}"
        bake_node.image = img
        
        # Make this node active (required for baking)
        for node in nodes:
            node.select = False
        bake_node.select = True
        nodes.active = bake_node
        
        # Configure bake settings based on type
        scene = bpy.context.scene
        scene.render.bake.margin = 4  # Margin to avoid seams
        
        if bake_type == 'DIFFUSE':
            scene.render.bake.use_pass_direct = False
            scene.render.bake.use_pass_indirect = False
            scene.render.bake.use_pass_color = True
        elif bake_type == 'ROUGHNESS':
            # Roughness needs special handling
            pass
        elif bake_type == 'NORMAL':
            scene.render.bake.normal_space = 'TANGENT'
        elif bake_type == 'AO':
            # AO settings
            scene.render.bake.margin = 8  # Larger margin for AO
        
        try:
            bpy.ops.object.bake(type=bake_type, save_mode='INTERNAL')
            img.pack()
            nodes.remove(bake_node)
            return img
        except Exception as e:
            print(f"  ⚠️  Failed to bake {channel_name}: {e}")
            nodes.remove(bake_node)
            bpy.data.images.remove(img)
            return None
    
    def _bake_light_map(self, material_name, bake_size, nodes):
        """Bake a light map (combined lighting without base color)
        
        This bakes all lighting information (direct, indirect, AO, shadows)
        WITHOUT the base color. This allows the frontend to swap tile textures
        while preserving all lighting information.
        
        The light map is multiplied with the base color texture in Three.js.
        """
        mat = bpy.data.materials.get(material_name)
        
        # Store the original base color connection
        principled = nodes.get("Principled BSDF")
        if not principled:
            return None
        
        base_color_input = principled.inputs["Base Color"]
        original_links = list(base_color_input.links)
        
        # Temporarily disconnect base color and set to white
        # This makes the bake capture only lighting, not the tile pattern
        for link in original_links:
            nodes.get(mat.node_tree).links.remove(link)
        base_color_input.default_value = (1.0, 1.0, 1.0, 1.0)  # Pure white
        
        # Create image for light map
        img = bpy.data.images.new(
            name=f"{material_name}_lightmap",
            width=bake_size,
            height=bake_size,
            alpha=False,
            float_buffer=False  # sRGB is fine for light maps
        )
        img.colorspace_settings.name = 'sRGB'
        
        # Create temporary image texture node for baking
        bake_node = nodes.new(type="ShaderNodeTexImage")
        bake_node.name = "Bake_Target_lightmap"
        bake_node.image = img
        
        # Make this node active
        for node in nodes:
            node.select = False
        bake_node.select = True
        nodes.active = bake_node
        
        # Configure bake settings for COMBINED (lighting only, no color)
        scene = bpy.context.scene
        scene.render.bake.margin = 4
        scene.render.bake.use_pass_direct = True      # Include direct lighting
        scene.render.bake.use_pass_indirect = True    # Include indirect/GI
        scene.render.bake.use_pass_color = False      # CRITICAL: Exclude base color!
        
        try:
            print(f"      Baking combined lighting (no color)...")
            bpy.ops.object.bake(type='COMBINED', save_mode='INTERNAL')
            img.pack()
            
            # Clean up
            nodes.remove(bake_node)
            
            # Restore original base color connections
            for link in original_links:
                mat.node_tree.links.new(link.from_socket, base_color_input)
            
            return img
            
        except Exception as e:
            print(f"  ⚠️  Failed to bake light map: {e}")
            nodes.remove(bake_node)
            bpy.data.images.remove(img)
            
            # Restore original base color connections
            for link in original_links:
                mat.node_tree.links.new(link.from_socket, base_color_input)
            
            return None
    
    def _setup_pbr_material_from_bakes(self, mat, nodes, links, baked_images, 
                                       mapping, uv_node, principled,
                                       mapping_scale, mapping_location, mapping_rotation):
        """Set up a PBR material using the baked texture channels"""
        
        # Remove old texture nodes and grout nodes
        base_color_node = nodes.get("BaseColor")
        grout_node_names = [n.name for n in nodes if n.name.startswith("Grout_")]
        
        for name in grout_node_names:
            node = nodes.get(name)
            if node:
                nodes.remove(node)
        
        if base_color_node:
            nodes.remove(base_color_node)
        
        # Remove old connections to Principled BSDF
        for link in list(links):
            if link.to_node == principled:
                links.remove(link)
        
        # Ensure we have a Mapping node
        if not mapping:
            mapping = nodes.new(type="ShaderNodeMapping")
            mapping.name = "Mapping"
            mapping.vector_type = 'POINT'
        
        # Restore mapping settings
        if mapping_scale:
            mapping.inputs["Scale"].default_value = mapping_scale
            mapping.inputs["Location"].default_value = mapping_location
            mapping.inputs["Rotation"].default_value = mapping_rotation
        
        # Connect UV to Mapping
        if uv_node and not mapping.inputs['Vector'].is_linked:
            uv_output = 'UV' if 'UV' in uv_node.outputs else uv_node.outputs[0]
            links.new(uv_node.outputs[uv_output], mapping.inputs['Vector'])
        
        # Create and connect texture nodes for each baked channel
        node_y_offset = 0
        
        if 'diffuse' in baked_images:
            diffuse_node = nodes.new(type="ShaderNodeTexImage")
            diffuse_node.name = "BaseColor"
            diffuse_node.image = baked_images['diffuse']
            diffuse_node.location = (mapping.location.x + 300, mapping.location.y + node_y_offset)
            links.new(mapping.outputs['Vector'], diffuse_node.inputs['Vector'])
            links.new(diffuse_node.outputs['Color'], principled.inputs['Base Color'])
            node_y_offset -= 300
        
        if 'roughness' in baked_images:
            roughness_node = nodes.new(type="ShaderNodeTexImage")
            roughness_node.name = "Roughness"
            roughness_node.image = baked_images['roughness']
            roughness_node.image.colorspace_settings.name = 'Non-Color'
            roughness_node.location = (mapping.location.x + 300, mapping.location.y + node_y_offset)
            links.new(mapping.outputs['Vector'], roughness_node.inputs['Vector'])
            links.new(roughness_node.outputs['Color'], principled.inputs['Roughness'])
            node_y_offset -= 300
        else:
            # If roughness not baked, ensure default value is set from material config
            # This will be exported to GLTF
            pass  # Already set in material_updater.py
        
        if 'normal' in baked_images:
            normal_node = nodes.new(type="ShaderNodeTexImage")
            normal_node.name = "Normal"
            normal_node.image = baked_images['normal']
            normal_node.image.colorspace_settings.name = 'Non-Color'
            normal_node.location = (mapping.location.x + 300, mapping.location.y + node_y_offset)
            
            # Normal maps need a Normal Map node
            normal_map_node = nodes.new(type="ShaderNodeNormalMap")
            normal_map_node.name = "Normal Map"
            normal_map_node.location = (mapping.location.x + 600, mapping.location.y + node_y_offset)
            
            links.new(mapping.outputs['Vector'], normal_node.inputs['Vector'])
            links.new(normal_node.outputs['Color'], normal_map_node.inputs['Color'])
            links.new(normal_map_node.outputs['Normal'], principled.inputs['Normal'])
            node_y_offset -= 300
        
        if 'ambient_occlusion' in baked_images:
            ao_node = nodes.new(type="ShaderNodeTexImage")
            ao_node.name = "AmbientOcclusion"
            ao_node.image = baked_images['ambient_occlusion']
            ao_node.image.colorspace_settings.name = 'Non-Color'
            ao_node.location = (mapping.location.x + 300, mapping.location.y + node_y_offset)
            
            # Mix AO with base color for subtle darkening
            if 'diffuse' in baked_images:
                mix_node = nodes.new(type="ShaderNodeMixRGB")
                mix_node.name = "AO_Mix"
                mix_node.blend_type = 'MULTIPLY'
                mix_node.inputs['Fac'].default_value = 0.5  # 50% influence
                mix_node.location = (mapping.location.x + 600, mapping.location.y)
                
                # Re-route diffuse through AO mix
                diffuse_node = nodes.get("BaseColor")
                if diffuse_node:
                    # Remove direct connection
                    for link in list(links):
                        if link.from_node == diffuse_node and link.to_node == principled:
                            links.remove(link)
                    
                    # Connect through mix node
                    links.new(diffuse_node.outputs['Color'], mix_node.inputs['Color1'])
                    links.new(ao_node.outputs['Color'], mix_node.inputs['Color2'])
                    links.new(mix_node.outputs['Color'], principled.inputs['Base Color'])
        
        # NEW: Handle light map (for frontend texture swapping)
        if 'light_map' in baked_images:
            lightmap_node = nodes.new(type="ShaderNodeTexImage")
            lightmap_node.name = "LightMap"
            lightmap_node.image = baked_images['light_map']
            lightmap_node.image.colorspace_settings.name = 'sRGB'
            lightmap_node.location = (mapping.location.x + 300, mapping.location.y + node_y_offset)
            
            # Connect to mapping for UV
            links.new(mapping.outputs['Vector'], lightmap_node.inputs['Vector'])
            
            # IMPORTANT: The light map will be exported to GLTF's lightMap property
            # In Three.js, it automatically multiplies: finalColor = baseColor × lightMap
            # We need to mark this for GLTF export - handled in export_gltf()
            
            # For Blender viewport, multiply light map with base color
            if 'diffuse' in baked_images:
                # Create a multiply node
                multiply_node = nodes.new(type="ShaderNodeMixRGB")
                multiply_node.name = "LightMap_Multiply"
                multiply_node.blend_type = 'MULTIPLY'
                multiply_node.inputs['Fac'].default_value = 1.0  # Full influence
                multiply_node.location = (mapping.location.x + 900, mapping.location.y)
                
                # Get the current base color output (might be from AO mix)
                base_color_output = None
                for link in list(links):
                    if link.to_node == principled and link.to_socket.name == 'Base Color':
                        base_color_output = link.from_socket
                        links.remove(link)
                        break
                
                if base_color_output:
                    # Connect: baseColor × lightMap → Principled
                    links.new(base_color_output, multiply_node.inputs['Color1'])
                    links.new(lightmap_node.outputs['Color'], multiply_node.inputs['Color2'])
                    links.new(multiply_node.outputs['Color'], principled.inputs['Base Color'])
                    print(f"      Light map connected (allows texture swapping in viewer)")
            
            node_y_offset -= 300
            
            links.new(mapping.outputs['Vector'], ao_node.inputs['Vector'])
    
    def render_scene(self, output_path):
        if not self.config.get('render', {}).get('enabled', False):
            return False
        
        render_config = self.config['render']
        scene = bpy.context.scene
        
        scene.render.engine = 'CYCLES'
        scene.cycles.samples = render_config.get('max_samples', 32)
        scene.render.resolution_x = render_config.get('resolution_x', 1920)
        scene.render.resolution_y = render_config.get('resolution_y', 1080)
        scene.render.resolution_percentage = 100
        
        scene.render.image_settings.file_format = 'PNG'
        scene.render.filepath = str(output_path)
        
        bpy.ops.render.render(write_still=True)
        return True
    
    def export_gltf(self, output_path):
        """Export the scene as GLTF/GLB for web viewing"""
        if not self.config.get('render', {}).get('gltf_export', False):
            return False
        
        gltf_config = self.config['render'].get('gltf_settings', {})
        
        # Bake procedural materials (including grout) if enabled
        if self.config.get('grout', {}).get('enabled', False):
            material_name = self.config.get('material_name', 'floor_tile')
            print(f"  Baking material with grout for GLTF export...")
            
            # Get channels to bake from config
            bake_channels = gltf_config.get('bake_channels', {
                'diffuse': True,
                'roughness': False,
                'normal': False,
                'ambient_occlusion': False
            })
            
            # Check if any channels are enabled
            if any(bake_channels.values()):
                channels_list = [k for k, v in bake_channels.items() if v]
                print(f"  📋 Baking channels: {', '.join(channels_list)}")
                
                baked_images = self.bake_material_channels(
                    material_name, 
                    bake_size=gltf_config.get('bake_resolution', 4096),
                    channels=bake_channels
                )
                
                if baked_images:
                    for channel, img in baked_images.items():
                        print(f"    • {channel}: {img.size[0]}x{img.size[1]}px")
                else:
                    print(f"  ⚠️  Baking failed, exporting without baked textures")
            else:
                print(f"  ℹ️  No bake channels enabled, exporting materials as-is")
        else:
            print(f"  Grout disabled, exporting materials as-is")
        
        # Determine format (glb is binary, more compact; gltf is JSON + separate files)
        export_format = gltf_config.get('format', 'GLB')  # 'GLB' or 'GLTF_SEPARATE'
        
        # Ensure correct extension
        output_path = Path(output_path)
        if export_format == 'GLB':
            output_path = output_path.with_suffix('.glb')
        else:
            output_path = output_path.with_suffix('.gltf')
        
        # Export settings - optimized for accurate geometry and materials
        bpy.ops.export_scene.gltf(
            filepath=str(output_path),
            export_format=export_format,
            # Geometry
            export_texcoords=True,  # Export UVs
            export_normals=True,  # Export vertex normals
            export_tangents=True,  # Required for normal maps
            use_mesh_edges=False,  # Don't export loose edges
            use_mesh_vertices=False,  # Don't export loose points
            # Materials
            export_materials='EXPORT',  # Export all materials
            export_image_format=gltf_config.get('image_format', 'AUTO'),  # AUTO, JPEG, WEBP, or NONE
            export_unused_images=False,  # Don't export unused images
            export_unused_textures=False,  # Don't export unused textures
            # Vertex colors (using new parameter name)
            export_vertex_color='MATERIAL',  # Export vertex colors when used by material
            export_all_vertex_colors=False,  # Only export used vertex colors
            export_attributes=True,  # Export custom attributes
            # Scene
            use_selection=False,  # Export entire scene
            use_visible=False,  # Export all objects (not just visible)
            use_renderable=False,  # Export all objects (not just renderable)
            export_cameras=gltf_config.get('export_cameras', False),  # Usually don't need cameras for web
            export_lights=gltf_config.get('export_lights', False),  # Usually don't need lights (we use Three.js lights)
            # Transform
            export_yup=True,  # Standard glTF orientation (+Y up)
            export_apply=True,  # Apply modifiers for accuracy
            # Extras
            export_extras=True,  # Export custom properties
            export_current_frame=True,  # Use current frame for transforms
            # Compression (disabled for accuracy)
            export_draco_mesh_compression_enable=False,  # No compression for maximum accuracy
            # Animation (disabled for static scenes)
            export_animations=False,  # Don't export animations
        )
        
        print(f"  ℹ️  Exported with real-world scale (meters). UV mapping and materials preserved.")
        
        return True
