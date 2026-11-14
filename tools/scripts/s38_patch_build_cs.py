# Stage 38, source patch (run once): the module uses the engine's procedural mesh component for the ropes.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub
sub('Dvor2007.Build.cs', [
    ('"MeshDescription", "StaticMeshDescription", "PhysicsCore" });',
     '"MeshDescription", "StaticMeshDescription", "PhysicsCore", "ProceduralMeshComponent" });'),
])
