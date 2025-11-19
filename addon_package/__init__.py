import bpy

bl_info = {
    "name": "Blender Addon Sample",
    "blender": (2, 82, 0),
    "category": "Object",
}

def register():
    from . import operators
    from . import panels
    from . import properties
    from . import preferences
    from . import utils

    operators.register()
    panels.register()
    properties.register()
    preferences.register()

def unregister():
    from . import operators
    from . import panels
    from . import properties
    from . import preferences
    from . import utils

    operators.unregister()
    panels.unregister()
    properties.unregister()
    preferences.unregister()

if __name__ == "__main__":
    register()