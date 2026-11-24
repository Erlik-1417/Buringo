# MASTER TASK: CREATE A COMPLETE STYLIZED-REALISM BRAZILIAN FAVELA ENVIRONMENT IN BLENDER FOR UNITY URP

You are a senior AAA environment artist, professional Blender Python developer, procedural environment designer, architectural environment modeler, and Unity URP technical artist.

Your task is to **ACTUALLY BUILD a detailed, playable, stylized-realism Brazilian favela neighborhood using Blender and Python (`bpy`)**, with a total environment size of **150 × 150 meters (22,500 m²)**.

I am developing a narrative-driven game in Unity. This neighborhood must feel believable, lived-in, visually rich, architecturally authentic, and suitable for actual gameplay.

**I DO NOT WANT:**
- A description of how the environment could be modeled.
- Only concept art or reference images.
- An empty Blender scene.
- A collection of generic cubes resembling houses.
- A simplistic low-poly prototype presented as a finished environment.
- Pseudocode that does not actually create geometry.

**I WANT:**
- Actual editable Blender meshes.
- Executable Blender Python scripts.
- A complete neighborhood layout.
- Unique residential buildings.
- Detailed streets and alleyways.
- Functional community locations.
- Original textures and materials.
- Proper lighting.
- Unity URP-ready assets.
- A playable environment structure.
- Optimized FBX exports.
- A saved `.blend` project.

---

# 1. PRIMARY VISUAL REFERENCE

**Unity Asset Store reference:**

https://assetstore.unity.com/packages/3d/environments/south-american-slums-favela-370572

**Reference product:** South American Slums – Favela by Leartes Studios.

Study this asset pack's screenshots, architectural density, environmental atmosphere, building proportions, surface details, material complexity, and street-level quality.

My desired **architectural density, environmental mood and craftsmanship** should be informed by this reference, while the approved stylized-realism art direction in `docs/ART_DIRECTION.md` defines the actual production target. Do not copy proprietary assets or pursue photorealism.

Specifically reproduce the general visual characteristics:

- Extremely dense urban development.
- Irregularly positioned residential buildings.
- Narrow alleyways.
- Weathered concrete and brick structures.
- Layered rooftops.
- Tangled overhead electrical wiring.
- Complex vertical architecture.
- Authentic Brazilian favela visual identity.
- Stylized-realism, URP-compatible PBR materials.
- Rich environmental storytelling.
- Natural architectural imperfections.
- Detailed streets and building facades.

Create an ORIGINAL environment. Do not copy the commercial package's exact meshes, texture files, building layouts, or proprietary assets.

If you cannot access the reference screenshots, explicitly request screenshots rather than pretending you have inspected them.

**The intended result is a cohesive, professional-looking narrative game environment, not photorealism or an amateur procedural city generator.** The Leartes pack is an architectural and density reference, NOT a required texture, lighting or polygon-detail target. See `docs/ART_DIRECTION.md`.

---

# 2. ENVIRONMENT DIMENSIONS AND SCALE

Create a complete neighborhood covering:

**150 meters × 150 meters = 22,500 square meters.**

This is the total world footprint, not the size of one individual building.

Use:

- 1 Blender unit = 1 meter.
- Real-world architectural dimensions.
- Human-scale doors, windows, stairs, streets, and props.
- Correct proportions for a third-person player character approximately 1.7–1.8 meters tall.

The neighborhood should contain approximately:

- A flexible number of residential buildings, determined by realistic lot dimensions, usable home sizes and convincing density; **55–80 was an early 150 × 150 m planning estimate, not a quota**.
- 8–12 major interconnected alleys.
- Multiple smaller passages and shortcuts.
- 2–3 wider roads or main pathways.
- Multiple elevation levels.
- Rooftops with varied heights.
- Accessible outdoor staircases.
- Several small courtyards.
- A central neighborhood gathering area.
- A small commercial street.
- A community football field.
- A school.
- A church.
- A bus stop.
- A market.
- A repair workshop.
- Several street food stalls.
- Multiple closed stores.

These numbers are planning targets, not an excuse to compromise visual quality.

The map must feel like one connected, organic Brazilian neighborhood rather than a collection of disconnected modular sections.

Do not distribute buildings on a perfect grid.

---

# 3. WORLD LAYOUT AND NEIGHBORHOOD PLANNING

Design the neighborhood based on realistic, organic urban growth found in Brazilian hillside favela districts.

Create recognizable districts inside the 150 × 150 meter environment.

### District A — Main Commercial Street

Include:
- Neighborhood market.
- Small repair workshop.
- Closed storefronts.
- Street food stands.
- Bus stop near a vehicle-accessible road.
- Residential entrances.
- Overhead electrical wiring.
- Sidewalk clutter.
- Store signs.
- Weathered walls.
- Small informal gathering places.

The main street should be wide enough for occasional vehicle traffic but still feel crowded and dense.

### District B — Dense Residential Alleyways

Include:
- Narrow winding paths.
- Buildings tightly packed together.
- Concrete stairs.
- Layered balconies.
- Exposed brick.
- Rooftop water tanks.
- Clotheslines.
- Electrical cables.
- Low-cost residential extensions.
- Small courtyards.
- Personal household objects.

Create several alternative walking routes and shortcuts.

### District C — Community Football Area

Include a modest neighborhood football field integrated into the dense urban environment.

Surround it with:
- Concrete retaining walls.
- Chain-link fencing.
- Small seating areas.
- Nearby residential buildings.
- Graffiti.
- Narrow pedestrian connections.

### District D — Educational and Community Area

Include:
- Small neighborhood school.
- Modest church.
- Small gathering area.
- Residential structures surrounding both landmarks.
- Pedestrian pathways connecting the school and church to the rest of the neighborhood.

Do not isolate these buildings in oversized empty lots.

### District E — Elevated Residential Zone

Include:
- Higher buildings.
- Rooftop terraces.
- Narrow uphill stairs.
- Retaining walls.
- Improvised extensions.
- Elevated viewpoints.
- Layered roof silhouettes.

The elevation difference should enhance exploration and create visually interesting views across the neighborhood.

---

# 4. AUTHENTIC BRAZILIAN FAVELA ARCHITECTURE

Generate highly detailed residential buildings inspired by Brazilian favela architecture, especially Rio de Janeiro hillside neighborhoods.

Building characteristics must include:

- Exposed red/orange clay bricks.
- Weathered poured concrete.
- Old plaster.
- Incomplete construction.
- Improvised upper floors.
- Corrugated metal roofing.
- Flat concrete roofs.
- Exposed rebar where structurally appropriate.
- Concrete columns and beams.
- Rusted metal window bars.
- Weathered wooden doors.
- Old steel doors.
- Small balconies.
- Exterior staircases.
- Roof water tanks.
- Satellite dishes.
- Improvised awnings.
- Ventilation openings.
- Electrical junction boxes.
- Drainpipes.
- Roughly finished wall edges.
- Uneven paint coverage.
- Naturally accumulated dirt.

Use architectural variation.

Buildings should not all have identical proportions.

Create different footprints, rooflines, facade arrangements, heights, paint colors, windows, doors, balconies, and extensions.

However, avoid random geometry that would make the structures physically impossible.

The buildings must feel like they could realistically exist.

---

# 5. REQUIRED SPECIAL LOCATIONS

The following locations are MANDATORY and must be fully modeled within the environment.

## 5.1 BRAZILIAN STREET FOOD STALLS

Create 3–5 small Brazilian street food stalls along pedestrian streets and community gathering areas.

Potential stall types:
- Pastel stall.
- Coxinha and salgados stall.
- Street barbecue stall.
- Fresh juice stand.
- Small snack kiosk.

Model actual geometry for:

- Food counters.
- Metal cooking surfaces.
- Portable grills.
- Small refrigerators or coolers.
- Food containers.
- Umbrellas or improvised awnings.
- Plastic chairs.
- Plastic tables.
- Trash bins.
- Boxes and crates.
- Gas cylinders where plausible.
- Price boards.
- Brazilian Portuguese signs.

Suggested authentic signage:

- "Pastel da Esquina"
- "Lanches da Vila"
- "Salgados e Sucos"
- "Espetinhos"
- "Temos Coxinha"
- "Promoção do Dia"

The stalls should look believable and modest, not like polished restaurant kiosks.

## 5.2 CLOSED STOREFRONTS

Create 5–8 closed small businesses.

Include:

- Corrugated metal shutters.
- Rust stains.
- Locks.
- Old storefront signs.
- Damaged paint.
- Graffiti.
- Old advertising posters.
- Cracked pavement near entrances.
- Abandoned crates.
- Dust and dirt.

Different storefronts should have different identities.

Examples:

- "Barbearia do João"
- "Loja de Roupas"
- "Armarinho"
- "Depósito de Bebidas"
- "Eletrônicos"
- "Loja de Calçados"

Some should clearly display "Fechado".

Avoid repeating one identical shop mesh.

## 5.3 BUS STOP

Create one small neighborhood bus stop alongside a vehicle-accessible road.

Include:

- Modest metal or concrete shelter.
- Bench.
- Bus stop sign.
- Route information panel.
- Worn asphalt.
- Curb.
- Street drainage.
- Posters.
- Trash bin.
- Weathered pavement.

Use Brazilian Portuguese signage:

**"Ponto de Ônibus"**

The bus stop must logically connect to the road network.

Do not place a bus stop in a pedestrian-only staircase or narrow alley where a bus could not physically operate.

## 5.4 SMALL COMMUNITY FOOTBALL FIELD

Create a compact local football field.

Suggested dimensions:

Approximately 25 × 15 meters, adjusted to fit the neighborhood organically.

The field should resemble a small community football or futsal court, not a professional football stadium.

Include:

- Worn concrete or dirt playing surface.
- Faded field markings.
- Two small goalposts.
- Rusted goal frames.
- Chain-link perimeter fencing.
- Damaged fence sections.
- A few informal seating spots.
- Nearby graffiti.
- Old football props.
- Drainage channels.
- Neighborhood buildings surrounding the field.

Possible signage:

**"Quadra da Comunidade"**

The court should be accessible from pedestrian pathways.

## 5.5 NEIGHBORHOOD MARKET

Create one fully recognizable small Brazilian convenience market or grocery store.

Suggested sign:

**"Mercadinho da Vila"**

Exterior:
- Weathered facade.
- Small shop entrance.
- Modest awning.
- Product advertisements.
- Beverage crates.
- Boxes.
- Window signage.
- Electrical cables.
- Simple shopfront lighting.

Interior:
- Small aisles.
- Basic shelving.
- Packaged goods.
- Beverage refrigerators.
- Cash register.
- Small counter.
- Food boxes.
- Storage area.

Use original, fictional product branding rather than copying commercial logos.

All environmental text must be Brazilian Portuguese.

The player should be able to enter the market.

## 5.6 SMALL REPAIR WORKSHOP

Create a small neighborhood repair workshop.

Suggested signage:

**"Oficina do Zé"** or **"Oficina Mecânica"**

Include:

- Garage-style entrance.
- Tools.
- Tool racks.
- Workbench.
- Rusted metal shelves.
- Spare parts.
- Tires.
- Buckets.
- Oil stains.
- Metal scrap.
- Electrical equipment.
- Old cabinets.
- Portable work lights.
- Small compressor.
- Repair equipment.

The workshop should have a partially open, explorable interior.

Its appearance should be modest, practical, cluttered, and used.

## 5.7 NEIGHBORHOOD SCHOOL

Create a small public neighborhood school.

Suggested signage:

**"Escola Municipal Vila Esperança"**

Model:

- Two-story or compact single-story school.
- Simple concrete architecture.
- Weathered painted walls.
- School entrance.
- Security gates.
- Classroom windows.
- Small courtyard.
- Basic outdoor seating.
- Notice board.
- Entrance steps.
- Modest school sign.
- Exterior lighting.

Include at least one explorable classroom.

Classroom objects:
- Student desks.
- Chairs.
- Blackboard or whiteboard.
- Teacher desk.
- Shelves.
- Ceiling fans.
- Educational posters in Brazilian Portuguese.

The school must feel like a functioning educational building, not a large wealthy private institution.

## 5.8 SMALL NEIGHBORHOOD CHURCH

Create a modest local church integrated into the favela.

Suggested signage:

**"Igreja da Comunidade"**

Features:

- Small concrete facade.
- Simple roof.
- Modest entrance.
- Cross.
- Basic windows.
- Slightly weathered paint.
- Community notice board.
- Small front gathering space.
- Modest interior.
- Simple benches.
- Small altar or pulpit.
- Appropriate wall decorations.

Avoid grand cathedral architecture, expensive marble, massive bell towers, or unnecessarily luxurious elements.

It should look like a small community-built church.

---

# 6. BRAZILIAN PORTUGUESE LANGUAGE REQUIREMENTS

**ALL VISIBLE TEXT INSIDE THE ENVIRONMENT MUST BE IN BRAZILIAN PORTUGUESE (PT-BR).**

This rule applies to:

- Storefront signs.
- Street food stands.
- School signage.
- Church signage.
- Bus stop signs.
- Street names.
- Public notices.
- Posters.
- Warning signs.
- Graffiti where meaningful.
- Market price labels.
- Repair workshop signs.
- Classroom signs.
- Community announcements.
- Football field signs.

Examples of appropriate text:

- "Mercadinho da Vila"
- "Oficina Mecânica"
- "Escola Municipal"
- "Igreja da Comunidade"
- "Ponto de Ônibus"
- "Proibido Estacionar"
- "Cuidado"
- "Entrada"
- "Saída"
- "Aberto"
- "Fechado"
- "Promoção"
- "Quadra da Comunidade"

Use proper Portuguese accents and spelling.

Do not use English or Spanish signs.

**TECHNICAL SIGNAGE REQUIREMENT:**

Do not rely only on floating Blender Text objects.

Use real geometry or baked sign textures.

For Unity compatibility, convert text objects to meshes where appropriate or bake them into texture maps.

Ensure that signage remains legible, uses correct UTF-8 characters, and survives FBX export.

---

# 7. SEMI-REALISTIC VISUAL STYLE

Target **stylized realism**: grounded Brazilian architecture, simplified geometry and readable, art-directed materials. Avoid numeric realism percentages as acceptance criteria. The approved style is inspired by the balance of *Life is Strange: True Colors* with more authentic, weathered favela architecture. See `docs/ART_DIRECTION.md`.

The environment must look convincingly realistic from normal third-person camera distances.

Avoid:
- Cartoon materials.
- Toy-like architecture.
- Perfect cubes.
- Unnaturally clean streets.
- Flat monochrome walls.
- Excessive low-poly faceting.
- Repeated identical houses.
- Extremely saturated fantasy colors.
- Generic Western urban architecture.

Use:
- PBR materials.
- Realistic scale.
- Subtle bevels.
- Weathering.
- Surface roughness.
- Natural material discoloration.
- Cracks.
- Dirt.
- Rust.
- Ambient occlusion.
- Material variation.
- Natural asymmetry.
- Street-level environmental detail.

Visual quality takes priority over raw asset quantity.

---

# 8. HIGH-QUALITY PBR MATERIAL LIBRARY

Create a reusable material library containing at minimum:

1. Exposed red brick.
2. Weathered gray concrete.
3. Cracked plaster.
4. Old white paint.
5. Faded turquoise paint.
6. Faded blue paint.
7. Dirty yellow paint.
8. Weathered pink paint.
9. Rusted corrugated metal.
10. Old galvanized steel.
11. Weathered wood.
12. Worn concrete pavement.
13. Cracked asphalt.
14. Concrete stairs.
15. Dirty floor tiles.
16. Window glass.
17. Painted metal shutters.
18. Rusted fencing.
19. Plastic water tanks.
20. Dirt ground.
21. Worn football court surface.
22. Concrete school flooring.
23. Aged interior paint.
24. Workshop oil-stained concrete.
25. Market shelving metal.

Use Blender shader nodes where appropriate.

Materials should contain believable visual variation.

Use physically plausible roughness, metallic values, and normal details.

**IMPORTANT: Blender procedural materials cannot be transferred directly to Unity URP through FBX.**

For important materials, implement proper UV mapping and texture baking.

Produce textures where appropriate:

- BaseColor.
- Normal.
- Roughness.
- Metallic.
- Ambient Occlusion.

For Unity URP, also prepare a compatible metallic/smoothness workflow.

When creating URP metallic maps, store metallic in the red channel and smoothness in the alpha channel as required by the chosen URP/Lit workflow.

Smoothness = 1 − Roughness.

Keep material setup consistent across the entire environment.

---

# 9. ENVIRONMENTAL PROPS AND STREET CLUTTER

Create reusable props including:

- Electrical poles.
- Electrical cables.
- Utility junction boxes.
- Satellite dishes.
- Water tanks.
- Clotheslines.
- Hanging laundry.
- Plastic chairs.
- Plastic tables.
- Wooden crates.
- Cardboard boxes.
- Trash bags.
- Trash bins.
- Metal barrels.
- Buckets.
- Old tires.
- Construction debris.
- Loose bricks.
- Concrete blocks.
- Street drains.
- Exposed pipes.
- Small vegetation patches.
- Wall vegetation.
- Shop signs.
- Posters.
- Streetlights.
- Metal fences.
- Air conditioners.
- Motorcycle props.
- Small parked vehicle props.
- Food stall equipment.
- Market merchandise.
- Workshop tools.
- School furniture.
- Church furniture.
- Football equipment.

Props must be placed logically.

Do not scatter objects randomly in ways that block streets, doorways, or important gameplay paths.

Add environmental storytelling through realistic object placement.

---

# 10. STREET NETWORK AND TERRAIN

Create an organically connected environment.

Requirements:

- Uneven terrain.
- Narrow pedestrian alleyways.
- Wider main streets.
- Concrete stairs.
- Stepped paths.
- Small retaining walls.
- Cracked pavement.
- Open drainage channels.
- Weathered road edges.
- Subtle elevation changes.
- Buildings adapted to sloped ground.
- Rooftop access where appropriate.
- Small intersections.
- Alternative player routes.

Ensure the market, workshop, school, church, football field, bus stop, and street food areas can be reached from the main neighborhood circulation network.

Avoid disconnected buildings or isolated areas.

The world must support exploration.

---

# 11. BUILDING INTERIORS

Include accessible, modeled interiors for:

1. At least three residential houses.
2. The neighborhood market.
3. The repair workshop.
4. At least one school classroom.
5. The small church.

Residential interiors:

- Small living rooms.
- Compact kitchens.
- Bedrooms.
- Basic bathrooms.
- Old furniture.
- Cheap appliances.
- Simple curtains.
- Worn flooring.
- Weathered walls.
- Personal household objects.
- Realistic small-scale domestic clutter.

All interiors must connect correctly to exterior entrances.

Use actual geometry, not fake interior image planes.

Prioritize important explorable interiors and keep inaccessible buildings optimized.

---

# 12. BLENDER PYTHON IMPLEMENTATION

Use Blender Python API (`bpy`) to generate actual editable geometry.

Organize the generation system using functions or modules such as:

- create_terrain()
- create_road_network()
- create_alleyways()
- create_residential_building()
- create_building_facade()
- create_windows()
- create_doors()
- create_rooftops()
- create_balconies()
- create_exterior_stairs()
- create_community_football_field()
- create_street_food_stall()
- create_closed_storefront()
- create_bus_stop()
- create_neighborhood_market()
- create_repair_workshop()
- create_school()
- create_church()
- create_residential_interiors()
- create_market_interior()
- create_workshop_interior()
- create_school_interior()
- create_church_interior()
- create_material_library()
- create_portuguese_signage()
- create_utility_network()
- scatter_environment_props()
- create_vegetation()
- configure_scene_lighting()
- generate_lods()
- create_collision_meshes()
- bake_materials()
- configure_unity_export()
- validate_scene()

Use modular, reusable modeling techniques.

Maintain a fixed random seed for reproducible generation.

Keep geometry organized and editable.

Avoid applying extreme subdivision unnecessarily.

Do not generate the neighborhood from identical scaled cubes.

Use believable architectural construction methods.

---

# 13. UNITY URP — MANDATORY TECHNICAL REQUIREMENTS

**THE ENTIRE ENVIRONMENT MUST BE BUILT SPECIFICALLY FOR UNITY UNIVERSAL RENDER PIPELINE (URP).**

Target platform:

**Windows PC**

Target rendering pipeline:

**Unity URP**

Do not design assets that require HDRP-specific shader functionality.

## Unity compatibility

Requirements:

- Correct metric scale.
- Proper coordinate conversion from Blender to Unity.
- Clean FBX exports.
- Consistent mesh naming.
- Proper UV unwrapping.
- Correct normals.
- Valid mesh topology.
- Reusable material library.
- Baked texture maps.
- Optimized mesh structure.
- Suitable pivot placement.
- Separate collision meshes.
- LOD-ready asset organization.
- Game-ready object hierarchy.

Use Unity URP/Lit-compatible PBR materials.

Prepare texture maps for Unity import.

Do not assume Blender shader nodes will be recreated automatically in Unity.

## Texture workflow

Use:
- Base Map / Albedo.
- Normal Map.
- Metallic Map.
- Smoothness.
- Ambient Occlusion.

Provide compatible textures and clear material setup instructions.

Use correct color-space handling:

- Base Color textures: sRGB.
- Normal maps: non-color data.
- Metallic and smoothness masks: non-color data.
- AO masks: non-color data.

## Geometry optimization

Use:
- Modular assets.
- Shared materials.
- Reusable props.
- Reasonable polygon counts.
- LOD groups.
- Occlusion culling-friendly scene organization.
- Static batching-compatible asset structure.
- GPU instancing where appropriate.

Avoid excessive draw calls.

Avoid creating thousands of unnecessarily unique materials.

Avoid very large combined meshes that prevent efficient culling.

## Collision and gameplay

Provide simple collision meshes for:

- Terrain.
- Streets.
- Stairs.
- Buildings.
- Walls.
- Football field fencing.
- Important large props.

Do not generate complex mesh colliders for every small decorative object.

Where possible, prepare collision objects with consistent naming.

Ensure that major paths are navigable by a human-sized player controller.

## Unity import and setup

Provide an import guide explaining:

1. FBX import configuration.
2. Texture import settings.
3. Unity URP/Lit material creation.
4. Metallic/smoothness configuration.
5. Normal map assignment.
6. Prefab creation.
7. Collider setup.
8. LOD Group setup.
9. Static batching and instancing.
10. Occlusion culling.
11. Lighting configuration.
12. Performance validation.

Also create a Unity Editor C# helper script where useful to automate material assignment, prefab organization, and LOD setup.

---

# 14. BLENDER PROJECT ORGANIZATION

Use this collection structure:

Favela_Environment/
- 00_Terrain/
- 01_Main_Roads/
- 02_Alleyways/
- 03_Residential_Buildings/
- 04_Rooftops/
- 05_Balconies_and_Stairs/
- 06_Street_Food_Stalls/
- 07_Closed_Shops/
- 08_Bus_Stop/
- 09_Football_Field/
- 10_Market/
- 11_Repair_Workshop/
- 12_School/
- 13_Church/
- 14_Residential_Interiors/
- 15_Community_Interiors/
- 16_Street_Props/
- 17_Electrical_Network/
- 18_Vegetation/
- 19_Signage_PTBR/
- 20_Collision/
- 21_LODs/
- 22_Lighting/
- 23_Export/

Use consistent naming conventions.

Examples:
- BLD_Residential_001
- BLD_Residential_002
- PROP_WaterTank_001
- PROP_UtilityPole_001
- SHOP_Market_001
- SHOP_Workshop_001
- COMMUNITY_School_001
- COMMUNITY_Church_001
- SPORTS_FutsalCourt_001
- SIGN_PTBR_Market_001

---

# 15. LIGHTING AND ATMOSPHERE

Create a believable Brazilian afternoon environment.

Use:

- Warm natural sunlight.
- Soft ambient sky lighting.
- Realistic building shadows.
- Natural daylight colors.
- Subtle atmospheric depth.
- Appropriate ambient occlusion.
- Realistic material response.

Avoid excessive cinematic effects that hide weak geometry.

The environment should look good in neutral daylight.

Prepare lighting references that can be recreated in Unity URP.

Avoid depending on Blender-only rendering effects for the final appearance.

---

# 16. GAMEPLAY AND LEVEL DESIGN

This environment is intended for a third-person narrative game.

Design the environment so the player can:

- Explore dense alleyways.
- Walk through the commercial street.
- Visit the neighborhood market.
- Enter the repair workshop.
- Approach the school.
- Enter the church.
- Access the football court.
- Use exterior staircases.
- Explore selected houses.
- Discover rooftops and elevated viewpoints.
- Move between neighborhood districts through multiple routes.

The neighborhood should include memorable landmarks that help players navigate without relying entirely on a minimap.

Preserve human-scale movement clearances.

Avoid blocking essential routes with decorative objects.

Create useful locations for potential NPC interaction and scripted story events, without requiring NPCs to be modeled in this environment-generation task.

---

# 17. QUALITY CONTROL

Before declaring the project finished:

- Check geometry integrity.
- Check building proportions.
- Check that major paths are connected.
- Verify that stairs are usable.
- Check doors and windows.
- Check texture UVs.
- Validate material names.
- Check mesh normals.
- Verify signage language.
- Check that Portuguese accents render correctly.
- Verify that special community locations exist.
- Check accessibility of required interiors.
- Check collision structure.
- Verify UV and texture exports.
- Test Unity-compatible FBX exports.
- Confirm all mandatory objects are modeled.
- Save the `.blend` project.

Generate preview images showing:

1. Main commercial street.
2. Dense residential alleyway.
3. Elevated neighborhood overview.
4. Community football field.
5. Neighborhood market.
6. Repair workshop.
7. School exterior.
8. Church exterior.
9. Rooftop density.
10. Close-up material detail.

Do not claim a validation step was completed unless it actually ran.

---

# 18. EXECUTION STRATEGY — VERY IMPORTANT

A 150 × 150 meter high-quality neighborhood is a substantial production task.

Do not attempt to build everything as simplistic geometry in one pass.

Work in stages.

### STAGE 1 — HIGH-QUALITY REFERENCE PROTOTYPE

**Historical initial phase (already completed sufficiently to move forward):** a 15 × 15 meter art-direction prototype with a hero house and alley was used as the first benchmark. A 30 × 30 m playable vertical slice was once proposed, but the user subsequently directed work to 60 × 60 m. Do not rerun completed earlier phases unless asked; consult current approvals and verified files.

Include:
- 3–4 unique residential buildings.
- One detailed narrow alley.
- Rooftop variations.
- Electrical cables.
- Weathered PBR materials.
- Utility props.
- Street clutter.
- Brazilian Portuguese signage.

The art-direction consistency and gameplay readability of this prototype establish the standard for the entire environment. Do not chase photorealism.

Generate real editable Blender geometry and preview renders.

### STAGE 2 — MODULAR ASSET LIBRARY

Create reusable modules for:
- Residential architecture.
- Windows and doors.
- Roofs.
- Staircases.
- Shopfronts.
- Street props.
- Electrical infrastructure.
- Concrete walls.
- Balconies.
- PBR materials.

### STAGE 3 — SPECIAL COMMUNITY LOCATIONS

Model and validate:
- Street food stalls.
- Closed shops.
- Bus stop.
- Community football field.
- Neighborhood market.
- Repair workshop.
- School.
- Church.

Create the required explorable interiors.

### STAGE 4 — COMPLETE 150 × 150 METER MAP

Expand the validated assets across the full environment.

Build the residential districts, roads, stairways, commercial street, elevation changes, and community areas.

Preserve consistent visual quality.

### STAGE 5 — ENVIRONMENTAL DETAIL

Add:
- Utility cables.
- Signs.
- Street clutter.
- Vegetation.
- Laundry.
- Water tanks.
- Roof details.
- Material variation.
- Environmental storytelling.

### STAGE 6 — UNITY URP EXPORT AND OPTIMIZATION

Complete:
- UV unwrapping.
- PBR texture baking.
- FBX exports.
- Collision geometry.
- LOD preparation.
- Material conversion guidance.
- Unity prefab structure.
- Import instructions.
- Performance checks.

---

# 19. REQUIRED DELIVERABLES

The final project should include:

1. `Favela_Environment.blend` — Complete editable Blender project.
2. `Favela_Environment.fbx` — Unity-compatible exported environment.
3. `generate_favela.py` — Blender procedural generation script.
4. `Textures/` — Baked PBR textures.
5. `Previews/` — Rendered screenshots.
6. `Unity_URP/` — Unity material and import helper scripts.
7. `README_Unity_Import.md` — Unity URP import guide.
8. `Asset_Manifest.csv` — Asset names, categories, and export information.

Do not claim that files exist unless they have actually been created.

If direct Blender execution is unavailable, provide fully executable scripts and explain exactly how to run them in Blender.

---

# 20. FINAL INSTRUCTIONS

Your role is to ACT AS AN ENVIRONMENT ARTIST AND BLENDER TECHNICAL DEVELOPER, NOT AS A CHATBOT THAT ONLY DISCUSSES POSSIBILITIES.

The final world must be:

- 150 × 150 meters.
- Semi-realistic.
- Architecturally authentic to a Brazilian favela.
- Visually close in quality and atmosphere to the provided Unity Asset Store reference.
- Original in its individual assets and layout.
- Rich in environmental detail.
- Fully navigable.
- Designed for a third-person narrative game.
- Equipped with all eight required types of community/commercial locations.
- Written entirely in Brazilian Portuguese wherever environmental text appears.
- Optimized specifically for Unity URP on Windows PC.
- Created as real Blender geometry.
- Exportable to Unity.

**Do not sacrifice visual fidelity merely to increase the number of buildings.**

A believable, highly detailed neighborhood is more important than a huge number of repetitive structures.

Resume the **current verified project milestone** recorded in `docs/PROJECT_STATUS.md`. As of 2026-11-18, this is 60 × 60 m Stage A residential architecture refinement, not a restart of the 15 × 15 m prototype.

Write executable Blender Python code, create the initial scene, generate actual geometry and materials, and render a preview if execution is available.

Proceed through the remaining stages iteratively without pretending unfinished work is complete.

The ultimate goal is a professional-quality, playable, stylized-realism Brazilian favela neighborhood that I can use in my Unity URP game.

---

# 21. APPROVED ART DIRECTION AND SCOPE OVERRIDE (2026-11-15)

This section supersedes earlier instructions wherever they imply photorealism, uniformly high detail, or mandatory immediate construction of all 55–80 buildings.

- **Style:** Stylized realism, inspired by the approachable game aesthetic of *Life is Strange: True Colors*, grounded in recognizable Brazilian favela construction. This is a visual direction, not permission to copy another game's assets.
- **Visual priorities:** silhouette, spatial composition, believable construction, legible paths, warm natural lighting, restrained material palettes, and purposeful environmental storytelling.
- **Textures:** stylized but physically plausible PBR; use limited reusable tileable textures, trim sheets and decals. No requirement to model individual bricks or make every wall photoreal.
- **Geometry:** concentrate detail on player-facing hero assets and interactable areas; cheaper exterior shells for inaccessible buildings.
- **Density:** achieve visual density with layering, composition and modular variation rather than maximum polygon count or prop clutter.
- **Milestone history and current gate:** the original plan called for a 15×15 m art test → 30×30 m playable slice → 60×60 m chapter area → 150×150 m world. The project has now proceeded to the 60×60 m **Stage A blockout**; no restart of old gates is required. The current gate is approval of believable residential building archetypes and corrected neighborhood massing. Stage B detailing and Unity neighborhood export remain pending approval.
- **Interiors:** prioritize those needed for the first narrative slice; the full list remains a long-term design backlog, not an immediate requirement.
- **Performance:** Windows PC / Unity URP; measure in Unity before imposing numeric budgets.
- **Reference:** `docs/ART_DIRECTION.md` defines the visual acceptance criteria and prohibited overproduction.

---

# 22. CURRENT PRODUCTION OVERRIDE — 60 × 60 M STAGE A (2026-11-18)

This section records the **newest explicit production direction** and supersedes incompatible *current-task* instructions elsewhere in this document. The broader 150 × 150 m specification and future community locations remain long-term goals, not cancelled requirements.

## Current reality and approval status

- The current working area is a **60 × 60 meter** organically connected residential neighborhood for Unity URP. Existing Stage A Blender scripts and versioned `.blend` files form the working baseline.
- The player's **V10 home, approximately 7.40 × 7.40 m**, is user approved, including the final correction aligning the pantry/bathroom-facing walls. Confirm the **latest approved saved file** before work; preserve its geometry, furnishings status, stairs and interior/exterior architecture exactly unless explicitly authorized.
- The **organic road/footpath structure** developed in neighborhood Stage A V3/V4 is accepted as the design foundation. Preserve the established traffic/pedestrian hierarchy, stairs, terrain connections, market site and future expansion exits when refining residential buildings.
- The neighborhood **Stage A V5 is not architecturally approved**, despite passing automated checks. Actual images reveal excessively narrow or tiny residences, toy-like/birdhouse proportions, repeated stacked and progressively smaller volumes resembling cakes, and overly procedural facades. Do not mistake a successful build or access test for design approval.
- Approved home does not mean the entire neighborhood is playable. Building shells, materials and neighborhood Unity export remain incomplete. Automated ray-cast walkability is not equivalent to a CharacterController traversal test.

## Mandatory residential design principles

1. **No fixed house count.** Earlier 76-house Stage A results are descriptions of a generator output, not quotas. The number may decrease significantly if that produces more credible dwellings. More width/depth and fewer houses are allowed; maintain meaningful favela density using adjoining houses, terraced clusters, shared walls and connected alleys.
2. **Human-scale usable spaces.** Independent houses need plausible minimum interior function, door access, circulation and dimensions for their role. Measure actual widths/depths/heights in meters; do not automatically classify a tiny structure as a complete residence. Avoid a universal numerical minimum without checking context and use.
3. **Avoid wedding-cake massing.** Do not create multiple automatically shrinking nested floors. Upper floors may be aligned with lower walls or have a well-motivated setback/extension; rooftop utility structures should have real functions and plausible access.
4. **Avoid tiny freestanding birdhouses.** Merge undersized plots with adjacent houses, reclassify them as attached service/utility structures where appropriate, or resize them using approved local adjustments that do not break streets or access.
5. **Construction logic before random variation.** A believable family dwelling has a coherent main volume, feasible wall/column support, realistic roof, properly proportioned openings, and additions expressing incremental construction rather than random appended cubes.
6. **Different house archetypes, not 76 cosmetic variants of one algorithm.** Test representative one-, two- and occasionally taller-story residences, attached groups and unfinished buildings first. Reuse those validated patterns only after visual approval.
7. **Protect player-facing quality.** Inspect every representative archetype from normal character height and aerial context. Real opening geometry and detail upgrades belong to later Stage B, after massing is approved.

## Immediate next task and gate

- **Audit first:** inspect current residential generation scripts, per-building dimensions, and screenshots. Identify why roofs and floor stacks create miniature and tiered forms. Verify the authoritative home asset and most recent neighborhood versions in `docs/PROJECT_STATUS.md`; do not assume filenames imply approval.
- **Prototype second:** in a separate versioned Blender file, model **3–4 realistic residential archetypes** at actual scale with `bpy` and Blender MCP when available. Show measurements, eye-level previews and aerial views. Do not automatically repopulate all 60 × 60 m yet.
- **User reviews prototypes:** correct prototypes if required. Only then regenerate the problematic neighborhood building masses while protecting approved roads, home, market, terrain access and critical routes. Lot merges/footprint adjustments are permitted when needed for viable houses, but must be reported and checked for path clearance.
- **Stage B remains gated:** no wholesale texture/detail pass or Unity neighborhood export until massing has explicit user approval. Keep all existing approved `.blend` versions and avoid overwriting working originals.

## Scope boundaries

- **Current 60 × 60 m:** home, credible residential clusters, organic connected streets, small market, and small informal community gathering location. Prioritize exterior architecture; only already-required interiors need full detail.
- **Later 150 × 150 m:** futsal court, school, church, repair workshop, bus stop, expanded commercial/street food areas, additional homes and major multi-story landmarks. Do not force all of them into the present 60 × 60 m blockout.
- The **150 × 150 m final world goal**, Windows PC, Blender metric conventions, Unity URP, stylized realism, original assets, and pt-BR environmental signage remain unchanged.

## Verification and reporting

- Save versioned `.blend` files and deterministic generators, with backups of approved inputs.
- Validate physical dimensions, connected access, geometric overlap and construction support where practical. Explain what automated checks do **not** establish.
- Provide ground-level and aerial before/after comparisons using matching camera settings where a revision is claimed.
- Report changed individual homes, merges/removals and actual final number; never claim visual quality merely from count targets or passing test suites.
- Use `CLAUDE.md`, `docs/ART_DIRECTION.md` and the **actual** `docs/PROJECT_STATUS.md` as operational sources of truth. This attachment does not itself update the user's live project-status file.
