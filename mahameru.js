// mahameru.js - Programmatic 3D Maha Meru geometry builder and highlight engine

class MahaMeru {
    constructor(scene, THREE) {
        this.scene = scene;
        this.THREE = THREE;
        this.group = new THREE.Group();
        this.scene.add(this.group);

        this.nodes = []; // list of node positions and meshes
        this.prevNodeIndex = -1;
        this.activeConnectionLine = null;

        // Materials
        this.goldMaterial = new this.THREE.MeshStandardMaterial({
            color: 0xFFD700,
            metalness: 0.6,
            roughness: 0.2,
            emissive: 0x221a00,
            transparent: false,
            side: this.THREE.DoubleSide
        });

        this.glassGoldMaterial = new this.THREE.MeshStandardMaterial({
            color: 0xFFD700,
            metalness: 0.5,
            roughness: 0.2,
            emissive: 0x332600,
            transparent: true,
            opacity: 0.65,
            side: this.THREE.DoubleSide
        });

        this.wireframeMaterial = new this.THREE.LineBasicMaterial({
            color: 0xFFD700,
            transparent: true,
            opacity: 0.8
        });

        this.nodeMaterial = new this.THREE.MeshBasicMaterial({
            color: 0x888888,
            transparent: true,
            opacity: 0.8
        });

        this.activeNodeMaterial = new this.THREE.MeshBasicMaterial({
            color: 0xFF3333,
            transparent: false
        });

        // Add a PointLight for active node glow
        this.glowLight = new this.THREE.PointLight(0xFF3333, 0, 50);
        this.group.add(this.glowLight);

        // Build the Meru
        this.buildMeru();
        this.defineNodes();
    }

    // Build 3D geometries programmatically
    buildMeru() {
        const THREE = this.THREE;

        // --- 1. Bhupura (Base) ---
        // Extrude a square with T-shaped gates
        const bhupuraShape = new THREE.Shape();
        const L = 100;
        const gw1 = 15; // inner gate width
        const gw2 = 25; // outer gate width
        const gd = 8;   // gate depth

        // Draw path starting from bottom-left corner
        bhupuraShape.moveTo(-L/2, -L/2);
        
        // Bottom side & gate
        bhupuraShape.lineTo(-gw1/2, -L/2);
        bhupuraShape.lineTo(-gw1/2, -L/2 - gd/2);
        bhupuraShape.lineTo(-gw2/2, -L/2 - gd/2);
        bhupuraShape.lineTo(-gw2/2, -L/2 - gd);
        bhupuraShape.lineTo(gw2/2, -L/2 - gd);
        bhupuraShape.lineTo(gw2/2, -L/2 - gd/2);
        bhupuraShape.lineTo(gw1/2, -L/2 - gd/2);
        bhupuraShape.lineTo(gw1/2, -L/2);
        bhupuraShape.lineTo(L/2, -L/2);

        // Right side & gate
        bhupuraShape.lineTo(L/2, -gw1/2);
        bhupuraShape.lineTo(L/2 + gd/2, -gw1/2);
        bhupuraShape.lineTo(L/2 + gd/2, -gw2/2);
        bhupuraShape.lineTo(L/2 + gd, -gw2/2);
        bhupuraShape.lineTo(L/2 + gd, gw2/2);
        bhupuraShape.lineTo(L/2 + gd/2, gw2/2);
        bhupuraShape.lineTo(L/2 + gd/2, gw1/2);
        bhupuraShape.lineTo(L/2, gw1/2);
        bhupuraShape.lineTo(L/2, L/2);

        // Top side & gate
        bhupuraShape.lineTo(gw1/2, L/2);
        bhupuraShape.lineTo(gw1/2, L/2 + gd/2);
        bhupuraShape.lineTo(gw2/2, L/2 + gd/2);
        bhupuraShape.lineTo(gw2/2, L/2 + gd);
        bhupuraShape.lineTo(-gw2/2, L/2 + gd);
        bhupuraShape.lineTo(-gw2/2, L/2 + gd/2);
        bhupuraShape.lineTo(-gw1/2, L/2 + gd/2);
        bhupuraShape.lineTo(-gw1/2, L/2);
        bhupuraShape.lineTo(-L/2, L/2);

        // Left side & gate
        bhupuraShape.lineTo(-L/2, gw1/2);
        bhupuraShape.lineTo(-L/2 - gd/2, gw1/2);
        bhupuraShape.lineTo(-L/2 - gd/2, gw2/2);
        bhupuraShape.lineTo(-L/2 - gd, gw2/2);
        bhupuraShape.lineTo(-L/2 - gd, -gw2/2);
        bhupuraShape.lineTo(-L/2 - gd/2, -gw2/2);
        bhupuraShape.lineTo(-L/2 - gd/2, -gw1/2);
        bhupuraShape.lineTo(-L/2, -gw1/2);
        bhupuraShape.lineTo(-L/2, -L/2);

        const extrudeSettings = { depth: 4, bevelEnabled: true, bevelSegments: 2, steps: 1, bevelSize: 1, bevelThickness: 1 };
        const bhupuraGeometry = new THREE.ExtrudeGeometry(bhupuraShape, extrudeSettings);
        const bhupuraMesh = new THREE.Mesh(bhupuraGeometry, this.goldMaterial);
        bhupuraMesh.rotation.x = Math.PI / 2; // Lie flat
        bhupuraMesh.position.y = -2; // adjust base center
        this.group.add(bhupuraMesh);

        // --- 2. Trivritta (Concentric Rings) ---
        const ringHeights = [2.2, 2.4, 2.6];
        const ringRadii = [44, 46, 48];
        ringRadii.forEach((radius, i) => {
            const geom = new THREE.TorusGeometry(radius, 0.6, 8, 64);
            const mesh = new THREE.Mesh(geom, this.goldMaterial);
            mesh.rotation.x = Math.PI / 2;
            mesh.position.y = ringHeights[i];
            this.group.add(mesh);
        });

        // --- 3. Shodasha Dalapadma (16 Petals) ---
        this.petals16Group = new THREE.Group();
        this.petals16Group.position.y = 3.5;
        this.group.add(this.petals16Group);
        const petal16Shape = new THREE.Shape();
        petal16Shape.moveTo(0, 0);
        petal16Shape.quadraticCurveTo(-4, 10, 0, 18);
        petal16Shape.quadraticCurveTo(4, 10, 0, 0);
        const petal16Geom = new THREE.ExtrudeGeometry(petal16Shape, { depth: 0.8, bevelEnabled: true, bevelSize: 0.2, bevelThickness: 0.2 });

        for (let i = 0; i < 16; i++) {
            const angle = (i * 2 * Math.PI) / 16;
            const petal = new THREE.Mesh(petal16Geom, this.goldMaterial);
            petal.rotation.x = Math.PI / 2;
            petal.rotation.y = angle - Math.PI / 2; // point outwards
            // Offset along the direction vector
            petal.position.x = 24 * Math.cos(angle);
            petal.position.z = 24 * Math.sin(angle);
            this.petals16Group.add(petal);
        }

        // --- 4. Ashta Dalapadma (8 Petals) ---
        this.petals8Group = new THREE.Group();
        this.petals8Group.position.y = 7.5;
        this.group.add(this.petals8Group);
        const petal8Shape = new THREE.Shape();
        petal8Shape.moveTo(0, 0);
        petal8Shape.quadraticCurveTo(-5, 8, 0, 14);
        petal8Shape.quadraticCurveTo(5, 8, 0, 0);
        const petal8Geom = new THREE.ExtrudeGeometry(petal8Shape, { depth: 0.8, bevelEnabled: true, bevelSize: 0.2, bevelThickness: 0.2 });

        for (let i = 0; i < 8; i++) {
            const angle = (i * 2 * Math.PI) / 8;
            const petal = new THREE.Mesh(petal8Geom, this.goldMaterial);
            petal.rotation.x = Math.PI / 2;
            petal.rotation.y = angle - Math.PI / 2;
            petal.position.x = 18 * Math.cos(angle);
            petal.position.z = 18 * Math.sin(angle);
            this.petals8Group.add(petal);
        }

        // --- Tiers 2-6: Programmatic Rings of Triangles ---
        // Stacking layers representing interlocking triangles
        this.buildTriangleTier(14, 14.5, 23.0, 12); // Tier 4: 14 Triangles
        this.buildTriangleTier(10, 20.0, 17.0, 18); // Tier 5: Outer 10 Triangles
        this.buildTriangleTier(10, 25.5, 13.0, 24); // Tier 6: Inner 10 Triangles
        this.buildTriangleTier(8, 31.0, 9.0, 30);   // Tier 7: 8 Triangles

        // --- Tier 8: Central Triangle (Trikona) ---
        this.buildCentralTriangle(36.5, 6.0, 35);

        // --- Tier 9: Apex Bindu ---
        const binduGeom = new THREE.SphereGeometry(1.5, 32, 32);
        const binduMesh = new THREE.Mesh(binduGeom, new THREE.MeshStandardMaterial({
            color: 0xFFD700,
            metalness: 1.0,
            roughness: 0.05,
            emissive: 0x332200
        }));
        binduMesh.position.set(0, 40.5, 0);
        this.group.add(binduMesh);
    }

    // Build a ring of 3D pyramids representing a triangle layer
    buildTriangleTier(count, height, radius, yRotationOffset) {
        const THREE = this.THREE;
        const tierGroup = new THREE.Group();
        tierGroup.position.y = height;
        this.group.add(tierGroup);

        // Create a 3-sided pyramid (representing a triangle in 3D)
        // ConeGeometry(radius, height, radialSegments)
        const pyramidGeom = new THREE.ConeGeometry(radius * 0.22, radius * 0.35, 3);
        const edgesGeom = new THREE.EdgesGeometry(pyramidGeom);

        for (let i = 0; i < count; i++) {
            const angle = (i * 2 * Math.PI) / count + (yRotationOffset * Math.PI / 180);
            const pyramid = new THREE.Mesh(pyramidGeom, this.glassGoldMaterial);
            
            // Wireframe overlay
            const wireframe = new THREE.LineSegments(edgesGeom, this.wireframeMaterial);
            pyramid.add(wireframe);

            pyramid.position.x = radius * Math.cos(angle);
            pyramid.position.z = radius * Math.sin(angle);
            
            // Point the pyramid inward/upward
            pyramid.lookAt(new THREE.Vector3(0, radius * 0.2, 0));
            pyramid.rotation.x += Math.PI / 4; 

            tierGroup.add(pyramid);
        }
    }

    // Build central triangle sloping downwards
    buildCentralTriangle(height, size, yPos) {
        const THREE = this.THREE;
        const geom = new THREE.ConeGeometry(size, 2, 3); // 3-sided flat cone
        const edges = new THREE.EdgesGeometry(geom);

        this.trikonaMesh = new THREE.Mesh(geom, this.glassGoldMaterial);
        const wireframe = new THREE.LineSegments(edges, this.wireframeMaterial);
        this.trikonaMesh.add(wireframe);

        this.trikonaMesh.position.set(0, height, 0);
        this.trikonaMesh.rotation.x = Math.PI; // point downwards
        this.trikonaMesh.rotation.y = Math.PI / 6; // align
        this.group.add(this.trikonaMesh);
    }

    // Define and create visible node spheres for all 136 deities in sequence
    defineNodes() {
        const THREE = this.THREE;
        const nodeGeom = new THREE.SphereGeometry(0.7, 16, 16);

        // We will generate the 3D coordinates for all 136 deities in sequence
        const coords = [];

        // 1. Nyasa Devis (6 nodes) - placed at outer base positions
        const nyasaCoords = [
            {x: -60, y: 1.0, z: -60}, {x: 60, y: 1.0, z: -60},
            {x: 60, y: 1.0, z: 60}, {x: -60, y: 1.0, z: 60},
            {x: -70, y: 1.0, z: 0}, {x: 70, y: 1.0, z: 0}
        ];
        nyasaCoords.forEach(c => coords.push(c));

        // 2. Tithi Nitya Devis (16 nodes) - outer concentric ring (radius 52, height 1.0)
        for (let i = 0; i < 16; i++) {
            const angle = (i * 2 * Math.PI) / 16;
            coords.push({ x: 52 * Math.cos(angle), y: 1.0, z: 52 * Math.sin(angle) });
        }

        // 3. Divyaugha Gurus (7 nodes) - circle of radius 49, height 1.4
        for (let i = 0; i < 7; i++) {
            const angle = (i * 2 * Math.PI) / 7;
            coords.push({ x: 49 * Math.cos(angle), y: 1.4, z: 49 * Math.sin(angle) });
        }

        // 4. Siddhaugha Gurus (4 nodes) - circle of radius 49, height 1.8
        for (let i = 0; i < 4; i++) {
            const angle = (i * 2 * Math.PI) / 4 + Math.PI/8;
            coords.push({ x: 49 * Math.cos(angle), y: 1.8, z: 49 * Math.sin(angle) });
        }

        // 5. Manavaugha Gurus (8 nodes) - circle of radius 49, height 2.2
        for (let i = 0; i < 8; i++) {
            const angle = (i * 2 * Math.PI) / 8 + Math.PI/16;
            coords.push({ x: 49 * Math.cos(angle), y: 2.2, z: 49 * Math.sin(angle) });
        }

        // 6. Avarana 1 (Bhupura - 29 nodes)
        // 11 Siddhis: Distributed on square line of size 46
        const sSize = 46;
        const sPoints = [
            [-sSize, -sSize], [-sSize, -sSize/2], [-sSize, 0], [-sSize, sSize/2], [-sSize, sSize],
            [0, sSize], [sSize, sSize], [sSize, 0],
            [sSize, -sSize], [0, -sSize], [-sSize/2, -sSize]
        ];
        sPoints.forEach(pt => coords.push({ x: pt[0], y: 2.0, z: pt[1] }));

        // 8 Matrika Devis: Circle of radius 46, height 2.2
        for (let i = 0; i < 8; i++) {
            const angle = (i * 2 * Math.PI) / 8;
            coords.push({ x: 46 * Math.cos(angle), y: 2.2, z: 46 * Math.sin(angle) });
        }

        // 10 Mudra Devis: Circle of radius 42, height 2.5
        for (let i = 0; i < 10; i++) {
            const angle = (i * 2 * Math.PI) / 10 + 0.1;
            coords.push({ x: 42 * Math.cos(angle), y: 2.5, z: 42 * Math.sin(angle) });
        }

        // 7. Avarana 2 (16 Petals - 16 nodes) - height 4.2
        for (let i = 0; i < 16; i++) {
            const angle = (i * 2 * Math.PI) / 16;
            coords.push({ x: 39 * Math.cos(angle), y: 4.2, z: 39 * Math.sin(angle) });
        }

        // 8. Avarana 3 (8 Petals - 8 nodes) - height 8.2
        for (let i = 0; i < 8; i++) {
            const angle = (i * 2 * Math.PI) / 8;
            coords.push({ x: 29 * Math.cos(angle), y: 8.2, z: 29 * Math.sin(angle) });
        }

        // 9. Avarana 4 (14 Triangles - 14 nodes) - height 15.5
        for (let i = 0; i < 14; i++) {
            const angle = (i * 2 * Math.PI) / 14 + (12 * Math.PI / 180);
            coords.push({ x: 23 * Math.cos(angle), y: 15.5, z: 23 * Math.sin(angle) });
        }

        // 10. Avarana 5 (10 Triangles - 10 nodes) - height 21.0
        for (let i = 0; i < 10; i++) {
            const angle = (i * 2 * Math.PI) / 10 + (18 * Math.PI / 180);
            coords.push({ x: 17 * Math.cos(angle), y: 21.0, z: 17 * Math.sin(angle) });
        }

        // 11. Avarana 6 (10 Triangles - 10 nodes) - height 26.5
        for (let i = 0; i < 10; i++) {
            const angle = (i * 2 * Math.PI) / 10 + (24 * Math.PI / 180);
            coords.push({ x: 13 * Math.cos(angle), y: 26.5, z: 13 * Math.sin(angle) });
        }

        // 12. Avarana 7 (8 Triangles - 8 nodes) - height 32.0
        for (let i = 0; i < 8; i++) {
            const angle = (i * 2 * Math.PI) / 8 + (30 * Math.PI / 180);
            coords.push({ x: 9 * Math.cos(angle), y: 32.0, z: 9 * Math.sin(angle) });
        }

        // 13. Avarana 8 (Triangle + Weapons - 7 nodes) - height 35.5 & 36.6
        // 4 weapons
        const wAngle = [0, Math.PI/2, Math.PI, 3*Math.PI/2];
        wAngle.forEach(angle => coords.push({ x: 8 * Math.cos(angle), y: 35.5, z: 8 * Math.sin(angle) }));
        // 3 vertices
        const tR = 5.0;
        coords.push({ x: 0, y: 36.6, z: -tR }); // Apex (North)
        coords.push({ x: -tR * 0.866, y: 36.6, z: tR * 0.5 }); // SW
        coords.push({ x: tR * 0.866, y: 36.6, z: tR * 0.5 }); // SE

        // 14. Avarana 9 (Bindu - 1 node) - apex height 40.5
        coords.push({ x: 0, y: 40.5, z: 0 });

        // Instantiate spheres in the 3D scene
        coords.forEach((coord, index) => {
            const sphere = new THREE.Mesh(nodeGeom, this.nodeMaterial);
            sphere.position.set(coord.x, coord.y, coord.z);
            this.group.add(sphere);

            this.nodes.push({
                index: index,
                pos: coord,
                mesh: sphere
            });
        });
    }


    // Highlight a node, turn on a glow light, and draw dynamic connection line
    highlightNode(index) {
        if (index < 0 || index >= this.nodes.length) {
            this.clearHighlight();
            return null;
        }

        const THREE = this.THREE;
        const activeNode = this.nodes[index];

        // Reset previous node style
        if (this.prevNodeIndex !== -1 && this.prevNodeIndex < this.nodes.length) {
            this.nodes[this.prevNodeIndex].mesh.material = this.nodeMaterial;
            this.nodes[this.prevNodeIndex].mesh.scale.set(1.0, 1.0, 1.0);
        }

        // Apply active styling
        activeNode.mesh.material = this.activeNodeMaterial;
        activeNode.mesh.scale.set(1.8, 1.8, 1.8);

        // Position point light at the active node
        this.glowLight.position.set(activeNode.pos.x, activeNode.pos.y + 1, activeNode.pos.z);
        this.glowLight.intensity = 25; // glow intensity
        this.glowLight.color.setHex(0xFF3333);

        // Draw connection line from previous node
        if (this.prevNodeIndex !== -1 && this.prevNodeIndex !== index) {
            if (this.activeConnectionLine) {
                this.group.remove(this.activeConnectionLine);
            }

            const pNode = this.nodes[this.prevNodeIndex];
            const points = [
                new THREE.Vector3(pNode.pos.x, pNode.pos.y, pNode.pos.z),
                new THREE.Vector3(activeNode.pos.x, activeNode.pos.y, activeNode.pos.z)
            ];

            const lineGeom = new THREE.BufferGeometry().setFromPoints(points);
            const lineMat = new THREE.LineBasicMaterial({
                color: 0xFF3333,
                linewidth: 2,
                transparent: true,
                opacity: 0.9
            });

            this.activeConnectionLine = new THREE.Line(lineGeom, lineMat);
            this.group.add(this.activeConnectionLine);
        }

        this.prevNodeIndex = index;
        return activeNode.pos; // return coordinates to adjust camera focus
    }

    clearHighlight() {
        if (this.prevNodeIndex !== -1 && this.prevNodeIndex < this.nodes.length) {
            this.nodes[this.prevNodeIndex].mesh.material = this.nodeMaterial;
            this.nodes[this.prevNodeIndex].mesh.scale.set(1.0, 1.0, 1.0);
            this.prevNodeIndex = -1;
        }
        this.glowLight.intensity = 0;
        if (this.activeConnectionLine) {
            this.group.remove(this.activeConnectionLine);
            this.activeConnectionLine = null;
        }
    }

    // Reactive animation based on Web Audio frequency spectrum
    animateWithAudio(frequencies) {
        if (!frequencies || frequencies.length === 0) return;

        // Extract average frequency bands
        const low = frequencies[1] || 0; // bass
        const mid = frequencies[10] || 0; // vocal frequencies
        const high = frequencies[30] || 0; // treble/bell

        // 1. Pulsate the whole Meru group slightly on bass
        const scaleVal = 1.0 + (low / 255) * 0.04;
        const fadeScale = window.meruFadeScale !== undefined ? window.meruFadeScale : 1.0;
        const finalScale = scaleVal * fadeScale;
        this.group.scale.set(finalScale, finalScale, finalScale);

        // 2. Adjust gold material emissive glow based on vocals/mid frequency
        const glowVal = (mid / 255) * 0.25;
        this.goldMaterial.emissive = new this.THREE.Color(glowVal, glowVal * 0.8, glowVal * 0.5);

        // 3. Make active node scale breathe slightly with high frequencies
        if (this.prevNodeIndex !== -1) {
            const activeNode = this.nodes[this.prevNodeIndex];
            const size = 1.8 + (high / 255) * 0.6;
            activeNode.mesh.scale.set(size, size, size);
        }
    }
}

// Export for ES modules or global load
if (typeof module !== 'undefined' && module.exports) {
    module.exports = MahaMeru;
} else {
    window.MahaMeru = MahaMeru;
}
