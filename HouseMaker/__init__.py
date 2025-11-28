bl_info = {
    "name": "House Maker Addon",
    "author": "Carlos-ss",
    "version": (1, 0),
    "blender": (4, 1, 0),
    "location": "View3D > Sidebar > House Maker",
    "description": "An addon to create houses in Blender",
    "warning": "",
    "wiki_url": "",
    "category": "Object",
}




import bpy
import math
from bpy_extras import view3d_utils
from bpy.app.handlers import persistent
from bpy.props import EnumProperty, FloatProperty, StringProperty


@persistent
def auto_start_click_detector(dummy):

    wm = bpy.context.window_manager

    for window in wm.windows:
        screen = window.screen
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                
                for region in area.regions:
                    if region.type == 'WINDOW':
                        print(">>> modal started in VIEW_3D WINDOW region")
                        with bpy.context.temp_override(
                            window=window,
                            area=area,
                            region=region,   
                        ):
                            bpy.ops.view3d.modal_click_detector('INVOKE_DEFAULT')
                        return 

# Properties

class HOUSEMAKER_Properties(bpy.types.PropertyGroup):
    offset_x: FloatProperty(
        name="Offset X",
        description="Offset in the X direction",
        default=0.0,
    )  # type: ignore

    offset_y: FloatProperty(
        name="Offset Y",
        description="Offset in the Y direction",
        default=0.0,
    )  # type: ignore

    offset_z: FloatProperty(
        name="Offset Z",
        description="Offset in the Z direction",
        default=0.0,
    )  # type: ignore

    name : StringProperty(
        name="Object Name",
        description="Name of the house object",
        default="HouseObject",
    )  # type: ignore

    roof_width: FloatProperty(
        name="Roof Width",
        description="Width of the roof (X axis)",
        default=2.0,
        min=0.0,
    )  # type: ignore

    roof_depth: FloatProperty(
        name="Roof Depth",
        description="Depth of the roof (Y axis)",
        default=2.0,
        min=0.0,
    )  # type: ignore

    wall_height: FloatProperty(
        name="Wall Height",
        description="Height where the roof starts (Z axis)",
        default=1.0,
        min=0.0,
    )  # type: ignore

    roof_pitch: FloatProperty(
        name="Roof Pitch (deg)",
        description="Angle of the roof in degrees",
        default=30.0,
        min=0.0,
        max=89.9,
    )  # type: ignore

    offset_target: EnumProperty(
        name="Axis",
        description="Which offset property to update",
        items=[
            ('X', "Offset X", "Update offset_x"),
            ('Y', "Offset Y", "Update offset_y"),
            ('Z', "Offset Z", "Update offset_z"),
        ],
        default='X',
    ) # type: ignore


    offset_value: FloatProperty(
        name="Value",
        description="Value to assign to the selected offset",
        default=0.0,
    ) # type: ignore


# Operators

class CLICKDETECT_OT_modal(bpy.types.Operator):
    bl_idname = "view3d.modal_click_detector"
    bl_label = "Click Detector"

    def modal(self, context, event):

        # ❕ 1. Area can be None
        if context.area is None or context.area.type != 'VIEW_3D':
            return {'PASS_THROUGH'}

        # ❕ 2. Region can be None
        region = context.region
        if region is None or region.type != 'WINDOW':
            return {'PASS_THROUGH'}

        # ❕ 3. region_data can also be None on some events
        rv3d = context.region_data
        if rv3d is None:
            return {'PASS_THROUGH'}

        if event.type == 'LEFTMOUSE' and event.value == 'CLICK':
            region = context.region
            rv3d = context.region_data
            depsgraph = context.evaluated_depsgraph_get()
            coord = (event.mouse_region_x, event.mouse_region_y)

            # Convert mouse to 3D ray
            view_vector = view3d_utils.region_2d_to_vector_3d(region, rv3d, coord)
            ray_origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, coord)

            hit, loc, norm, face, obj, matrix = context.scene.ray_cast(
                depsgraph,
                ray_origin,
                view_vector
            )

            props = context.scene.housemaker_props
            if hit:
                rename_active_object(props, newName=obj.name)
                
                print("Clicked object:", obj.name)
            else:

                props.name = ""
                print("Clicked empty space")

        return {'PASS_THROUGH'}

    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

class HOUSEMAKER_OT_add_house_module(bpy.types.Operator):
    """Add a basic house module (block)"""
    bl_idname = "housemaker.add_house_module"
    bl_label = "Add House Module"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # For now it's a cube, but conceptually it's a "house module"
        props = context.scene.housemaker_props

        bpy.ops.mesh.primitive_cube_add()
        obj = context.active_object

        if not obj:
            self.report({'WARNING'}, "Failed to add house module")
            return {'CANCELLED'}

        # Apply the persistent scene name to the newly created object so
        # it doesn't inherit the previously selected object's name.
        obj.name = "HouseObject"
        props.name = obj.name

        self.report({'INFO'}, f"House module added: {obj.name}")
        return {'FINISHED'}

class HOUSEMAKER_OT_move_active(bpy.types.Operator):
    """Move the active house object"""
    bl_idname = "housemaker.move_active"
    bl_label = "Move Active House Object"
    bl_description = "Moves the active object to the given offsets"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.housemaker_props
        obj = context.active_object

        if not obj:
            self.report({'WARNING'}, "No active object to move")
            return {'CANCELLED'}
        
        if props.offset_target == 'X':
            props.offset_x = props.offset_value
        elif props.offset_target == 'Y':
            props.offset_y = props.offset_value
        elif props.offset_target == 'Z':
            props.offset_z = props.offset_value


        obj.location.x = props.offset_x
        obj.location.y = props.offset_y
        obj.location.z = props.offset_z

        self.report({'INFO'}, f"Moved {obj.name} to {tuple(obj.location)}")
        return {'FINISHED'}

class HOUSEMAKER_OT_apply_rename(bpy.types.Operator):
    """Apply the persistent name to the active object"""
    bl_idname = "housemaker.apply_rename"
    bl_label = "Apply Rename to Active"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.housemaker_props
        obj = context.active_object

        if not obj:
            self.report({'WARNING'}, "No active object to rename")
            return {'CANCELLED'}

        rename_active_object(obj, newName=props.name)
        self.report({'INFO'}, f"Renamed active object to {obj.name}")
        return {'FINISHED'}

class HOUSEMAKER_OT_add_roof(bpy.types.Operator):
    
    """Add a simple slanted (gable) roof"""
    bl_idname = "housemaker.add_roof"
    bl_label = "Add Slanted Roof"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.housemaker_props

        w = props.roof_width
        d = props.roof_depth
        wall_h = props.wall_height
        pitch_deg = props.roof_pitch

        # prevent degenerate geometry
        if w <= 0 or d <= 0:
            self.report({'WARNING'}, "Roof width and depth must be > 0")
            return {'CANCELLED'}

        half_span = w / 2.0
        angle_rad = math.radians(pitch_deg)
        roof_h = math.tan(angle_rad) * half_span if pitch_deg > 0 else 0.0

        # vertices: front (y=-d/2) and back (y=+d/2)
        verts = [
            (-w/2, -d/2, wall_h),            # 0 left eave front
            ( w/2, -d/2, wall_h),            # 1 right eave front
            ( 0.0, -d/2, wall_h + roof_h),   # 2 ridge front

            (-w/2,  d/2, wall_h),            # 3 left eave back
            ( w/2,  d/2, wall_h),            # 4 right eave back
            ( 0.0,  d/2, wall_h + roof_h),   # 5 ridge back
        ]

        faces = [
            (0, 1, 2),      # front triangle
            (3, 5, 4),      # back triangle
            (0, 2, 5, 3),   # left slope
            (1, 4, 5, 2),   # right slope
        ]

        mesh = bpy.data.meshes.new("Roof_mesh")
        mesh.from_pydata(verts, [], faces)
        mesh.update()

        obj = bpy.data.objects.new("Roof", mesh)
        context.collection.objects.link(obj)
        context.view_layer.objects.active = obj
        obj.select_set(True)

        self.report({'INFO'}, f"Added roof: {obj.name}")
        return {'FINISHED'}

# Panels 

# main UI panel
class HOUSEMAKER_PT_main_panel(bpy.types.Panel):
    bl_label = "House Maker"
    bl_idname = "HOUSEMAKER_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "House Maker"

    def draw(self, context):
    
        layout = self.layout
        layout.label(text="House Maker Addon")


# House modules panel 
class HOUSEMAKER_PT_house_modules_panel(bpy.types.Panel):
    bl_label = "House Modules"
    bl_idname = "HOUSEMAKER_PT_house_modules_panel"
    bl_parent_id = "HOUSEMAKER_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "House Maker"

    def draw(self, context):
        pass

# House module subpanels
class HOUSEMAKER_PT_walls_panel(bpy.types.Panel):
    bl_label = "Wall Settings"
    bl_idname = "HOUSEMAKER_PT_walls_panel"
    bl_parent_id = "HOUSEMAKER_PT_house_modules_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "House Maker"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        # props = context.scene.housemaker_props

        layout.label(text="Wall settings will go here.")


class HOUSEMAKER_PT_roof_panel(bpy.types.Panel):
    bl_label = "Roof Setttings"
    bl_idname = "HOUSEMAKER_PT_roof_panel"
    bl_parent_id = "HOUSEMAKER_PT_house_modules_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "House Maker"
    bl_options = {'DEFAULT_CLOSED'}
    
    def draw(self, context):

        layout = self.layout
        props = context.scene.housemaker_props

        col = layout.column(align=True)
        col.prop(props, "roof_width")
        col.prop(props, "roof_depth")
        col.prop(props, "wall_height")
        col.prop(props, "roof_pitch")
        layout.operator("housemaker.add_roof", text="Add Slanted Roof")

class HOUSEMAKER_PT_house_module_footer(bpy.types.Panel):
    bl_label = ""
    bl_idname = "HOUSEMAKER_PT_house_module_footer"
    bl_parent_id = "HOUSEMAKER_PT_house_modules_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "House Maker"
    bl_options = {'HIDE_HEADER'}

    def draw(self, context):
        layout = self.layout
        layout.operator("housemaker.add_house_module", text="Add House Module")
# House module subpanels


# Move house panel 
class HOUSEMAKER_PT_move_panel(bpy.types.Panel):
    bl_label = "Move House"
    bl_idname = "HOUSEMAKER_PT_move_panel"
    bl_parent_id = "HOUSEMAKER_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "House Maker"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        props = context.scene.housemaker_props

        col = layout.column(align=True)
        col.prop(props, "offset_target", text="Property")
        col.prop(props, "offset_value", text="Value")
        layout.operator("housemaker.move_active", text="Move Active House Object")



# Rename panel
class HOUSEMAKER_PT_rename_panel(bpy.types.Panel):
    bl_label = "Rename Active Object"
    bl_idname = "HOUSEMAKER_PT_rename_panel"
    bl_parent_id = "HOUSEMAKER_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "House Maker"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        props = context.scene.housemaker_props
    
        if props.name != "":
            layout.prop(props, "name", text="Rename Active Object")
            layout.operator("housemaker.apply_rename", text="Apply Rename to Active")
        
        else:
            layout.label(text="No active object selected")



# Utility Functions

def rename_active_object(obj, newName=""):
     obj.name = newName


# Registration

classes = (
    HOUSEMAKER_Properties,
    HOUSEMAKER_OT_add_house_module,
    HOUSEMAKER_OT_move_active,
    HOUSEMAKER_OT_apply_rename,
    HOUSEMAKER_OT_add_roof,
    # panels 
    HOUSEMAKER_PT_main_panel,
    # panels - House Modules
    HOUSEMAKER_PT_house_modules_panel,
    HOUSEMAKER_PT_walls_panel,
    HOUSEMAKER_PT_roof_panel,
    HOUSEMAKER_PT_house_module_footer,
    # panels - House Modules
    # panels - Config
    HOUSEMAKER_PT_rename_panel,
    HOUSEMAKER_PT_move_panel,
    # panels - Config

    CLICKDETECT_OT_modal
    
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)

    # Attach properties to the Scene so `scene.housemaker_props` works
    bpy.types.Scene.housemaker_props = bpy.props.PointerProperty(
        type=HOUSEMAKER_Properties
    )

    if auto_start_click_detector not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(auto_start_click_detector)

    # Start the click detector immediately
    auto_start_click_detector(None)






def unregister():

    if auto_start_click_detector in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(auto_start_click_detector)

    # Remove custom Scene property
    del bpy.types.Scene.housemaker_props

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)





if __name__ == "__main__":
    register()
