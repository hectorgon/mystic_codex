// app.js - Main controller for the Khadgamala Stotram 3D Visualization

let scene, camera, renderer, controls;
let meru;
let audio, audioContext, analyser, dataArray;
let isPlaying = false;
let autoOrbit = true;
let activeItemIndex = -1;
let deityMap = []; // Maps stotram items to deity node indices
let lookAtTarget;

// Visualizer canvas in the footer
let vizCanvas, vizCtx;

// Video rendering mode variables
let isRenderMode = false;
window.audioDecoded = false;
window.audioBuffer = null;

// Parse query params to detect render mode
const urlParams = new URLSearchParams(window.location.search);
isRenderMode = urlParams.get('render') === 'true';

// Fetch and decode local MP3 file offline to enable deterministic visualizer animation
async function decodeAudioOffline() {
    try {
        console.log("Render mode active. Decoding audio file offline...");
        const loaderText = document.querySelector('#loader-screen p');
        if (loaderText) {
            loaderText.textContent = "Decoding audio for video rendering...";
        }

        const response = await fetch('corpus/Sri-Devi-Khadgamala-Stotram.mp3');
        const arrayBuffer = await response.buffer ? await response.buffer() : await response.arrayBuffer();
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        const tempCtx = new AudioContextClass();
        window.audioBuffer = await tempCtx.decodeAudioData(arrayBuffer);
        window.audioDecoded = true;
        console.log("Audio file decoded successfully. Duration:", window.audioBuffer.duration, "s");

        // Hide loading screen when decoded
        const loader = document.getElementById('loader-screen');
        if (loader) {
            loader.classList.add('fade-out');
        }
    } catch (e) {
        console.error("Failed to decode audio offline:", e);
        const loaderText = document.querySelector('#loader-screen p');
        if (loaderText) {
            loaderText.textContent = "Error decoding audio file. Rendering blocked.";
        }
    }
}

// Compute volume envelope (RMS amplitude) at a specific timestamp in seconds
function getAudioAmplitude(time) {
    if (!window.audioBuffer) return 0;
    const sampleRate = window.audioBuffer.sampleRate;
    const startSample = Math.floor(time * sampleRate);
    const channelData = window.audioBuffer.getChannelData(0); // left channel
    let sum = 0;
    const windowSize = 1024;
    for (let i = 0; i < windowSize; i++) {
        const sampleIdx = startSample + i;
        if (sampleIdx < channelData.length) {
            sum += channelData[sampleIdx] * channelData[sampleIdx];
        }
    }
    return Math.sqrt(sum / windowSize);
}

// Expose frame rendering function globally to the headless capture script
window.renderFrame = function(frameNumber) {
    if (!window.audioDecoded || !window.audioBuffer) {
        return "NOT_READY";
    }

    const fps = 30;
    const dt = 1.0 / fps;
    const currentTime = frameNumber * dt;

    if (currentTime >= window.audioBuffer.duration) {
        return "COMPLETE";
    }

    // 1. Precise camera auto-orbit rotation mapping (frame-rate independent)
    if (autoOrbit) {
        meru.group.rotation.y = frameNumber * 0.0015;
    }

    // 2. Advance visualization sync and lock camera targets instantly (no lerp damping for clean frames)
    updateSync(currentTime);
    controls.target.copy(lookAtTarget);
    controls.update();
    updateLyricsFade(currentTime);

    // 3. Extract audio volume and animate Meru geometry
    const amp = getAudioAmplitude(currentTime);
    const fakeFreq = new Uint8Array(32);
    for (let i = 0; i < 32; i++) {
        // Map RMS amplitude to 0-255 frequency values with natural roll-off
        const val = Math.min(255, amp * 255 * (2.2 - (i / 15)));
        fakeFreq[i] = val > 0 ? val : 0;
    }
    meru.animateWithAudio(fakeFreq);

    // 4. Update visualizer canvas on screen
    if (vizCtx) {
        drawVisualizer(fakeFreq);
    }

    // 5. Trigger WebGL render pipeline
    renderer.render(scene, camera);

    return "OK";
};


function init() {
    // Hide loading screen or show Begin Sadhana button when ready
    const loader = document.getElementById('loader-screen');
    const startBtn = document.getElementById('btn-start-sadhana');
    const spinner = document.getElementById('loader-spinner');
    const loaderText = document.getElementById('loader-text');
    
    if (loader) {
        if (isRenderMode) {
            // Render mode: auto-hide the loading screen once decoded (handled in decodeAudioOffline)
            setTimeout(() => {
                loader.classList.add('fade-out');
            }, 1000);
        } else {
            // Normal mode: show "Begin Sadhana" button when loading is complete
            setTimeout(() => {
                if (spinner) spinner.style.display = 'none';
                if (loaderText) loaderText.textContent = "Sadhana is ready";
                if (startBtn) {
                    startBtn.style.display = 'block';
                    startBtn.addEventListener('click', () => {
                        // Initialize audio and start play
                        togglePlay();
                        loader.classList.add('fade-out');
                    });
                } else {
                    loader.classList.add('fade-out');
                }
            }, 1000);
        }
    }

    // 1. Build Deity Index Mapping
    let deityCount = 0;
    STOTRAM_DATA.forEach((item, index) => {
        if (item.isDeity) {
            item.deityIndex = deityCount++;
        } else {
            item.deityIndex = -1;
        }
    });
    console.log(`Mapped ${deityCount} deities to 3D nodes.`);

    // 2. Setup Three.js Scene
    const container = document.getElementById('webgl-canvas-container');
    scene = new THREE.Scene();
    scene.fog = null;

    // Camera
    camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 1, 1000);
    camera.position.set(0, 60, 140);
    lookAtTarget = new THREE.Vector3(0, 20, 0);

    // Renderer
    renderer = new THREE.WebGLRenderer({ 
        canvas: document.getElementById('webgl-canvas'), 
        antialias: true, 
        alpha: true,
        preserveDrawingBuffer: true
    });
    renderer.setClearColor(0x000000, 0);
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.0;

    // Controls
    controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = !isRenderMode;
    controls.dampingFactor = 0.05;
    controls.maxPolarAngle = Math.PI / 2 - 0.05; // Don't go below floor
    controls.minDistance = 20;
    controls.maxDistance = 250;
    controls.target.copy(lookAtTarget);

    // 3. Lighting
    const ambientLight = new THREE.AmbientLight(0x1a1a2e, 0.8);
    scene.add(ambientLight);

    const dirLight1 = new THREE.DirectionalLight(0xffffff, 1.5);
    dirLight1.position.set(50, 100, 50);
    scene.add(dirLight1);

    const dirLight2 = new THREE.DirectionalLight(0x8e8ebf, 0.8);
    dirLight2.position.set(-50, 30, -50);
    scene.add(dirLight2);

    const pointLightPurple = new THREE.PointLight(0x9933ff, 5, 100);
    pointLightPurple.position.set(0, 10, 0);
    scene.add(pointLightPurple);

    // 4. Background Starfield
    const starsGeom = new THREE.BufferGeometry();
    const starsCount = 1500;
    const starsPositions = new Float32Array(starsCount * 3);
    for (let i = 0; i < starsCount * 3; i += 3) {
        starsPositions[i] = (Math.random() - 0.5) * 400;
        starsPositions[i+1] = (Math.random() - 0.5) * 400;
        starsPositions[i+2] = (Math.random() - 0.5) * 400;
    }
    starsGeom.setAttribute('position', new THREE.BufferAttribute(starsPositions, 3));
    const starsMaterial = new THREE.PointsMaterial({
        color: 0xffffff,
        size: 0.8,
        transparent: true,
        opacity: 0.6,
        sizeAttenuation: true
    });
    const starField = new THREE.Points(starsGeom, starsMaterial);
    scene.add(starField);

    // 5. Floor Sacred Grid
    const gridGeom = new THREE.RingGeometry(1, 130, 64);
    const gridEdges = new THREE.EdgesGeometry(gridGeom);
    const gridMat = new THREE.LineBasicMaterial({ color: 0x3d2b63, transparent: true, opacity: 0.25 });
    const gridMesh = new THREE.LineSegments(gridEdges, gridMat);
    gridMesh.rotation.x = Math.PI / 2;
    gridMesh.position.y = -3;
    scene.add(gridMesh);

    // 6. Build the 3D Maha Meru
    meru = new MahaMeru(scene, THREE);

    // 7. Setup Audio element
    audio = document.getElementById('stotram-audio');
    setupAudioListeners();

    // 8. Populate Sidebar Lyrics
    populateLyrics();

    // 9. Setup Visualizer Canvas
    vizCanvas = document.getElementById('visualizer-canvas');
    if (vizCanvas) {
        vizCtx = vizCanvas.getContext('2d');
    }

    // 10. Handle window resizing
    window.addEventListener('resize', onWindowResize);

    // 11. Initialise rendering based on mode
    if (isRenderMode) {
        // Disable CSS transitions during headless rendering to ensure frame-by-frame synchrony
        const style = document.createElement('style');
        style.textContent = `
            .active-lyrics-overlay, .lyric-item, .lyrics-container {
                transition: none !important;
                animation: none !important;
            }
        `;
        document.head.appendChild(style);

        // Turn off auto-orbit control updates inside requestAnimationFrame
        autoOrbit = true; 
        decodeAudioOffline();
    } else {
        // Start real-time rendering loop
        animate();
    }
}


// Populate the sidebar panel with scrolling lyrics
function populateLyrics() {
    const container = document.getElementById('lyrics-list');
    container.innerHTML = '';

    STOTRAM_DATA.forEach((item, index) => {
        const div = document.createElement('div');
        div.className = 'lyric-item interactive';
        div.id = `lyric-item-${index}`;
        
        // Single name or large block formatting
        const textFormatted = item.text.replace(/\n/g, '<br>');
        const transFormatted = item.translation ? item.translation.replace(/\n/g, '<br>') : '';
        
        div.innerHTML = `
            <p class="lyric-text">${textFormatted}</p>
            <p class="lyric-trans">${transFormatted}</p>
            <p class="lyric-sec">${item.section}</p>
        `;

        // Click to seek to that timestamp
        div.addEventListener('click', () => {
            audio.currentTime = item.time;
            updateSync(item.time);
            if (!isPlaying) {
                togglePlay();
            }
        });

        container.appendChild(div);
    });
}

// Setup audio event listeners and sync controls
function setupAudioListeners() {
    const playBtn = document.getElementById('btn-play');
    const timeline = document.getElementById('slider-timeline');
    const volumeSlider = document.getElementById('slider-volume');
    const currentTimeText = document.getElementById('time-current');
    const totalTimeText = document.getElementById('time-total');

    playBtn.addEventListener('click', togglePlay);

    // Audio timeline updates
    audio.addEventListener('timeupdate', () => {
        const curr = audio.currentTime;
        const dur = audio.duration || 352;
        timeline.value = (curr / dur) * 100;
        currentTimeText.textContent = formatTime(curr);
        updateSync(curr);
    });

    audio.addEventListener('loadedmetadata', () => {
        totalTimeText.textContent = formatTime(audio.duration);
    });

    timeline.addEventListener('input', () => {
        const dur = audio.duration || 352;
        audio.currentTime = (timeline.value / 100) * dur;
    });

    volumeSlider.addEventListener('input', () => {
        audio.volume = volumeSlider.value / 100;
    });

    // Auto toggle orbit rotation button
    const rotateBtn = document.getElementById('btn-rotate');
    rotateBtn.addEventListener('click', () => {
        autoOrbit = !autoOrbit;
        rotateBtn.classList.toggle('active', autoOrbit);
        rotateBtn.style.borderColor = autoOrbit ? 'var(--neon-blue)' : 'var(--gold)';
        rotateBtn.style.color = autoOrbit ? 'var(--neon-blue)' : 'var(--gold)';
    });
}

function formatTime(secs) {
    const m = Math.floor(secs / 60);
    const s = Math.floor(secs % 60);
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

// Toggle audio play/pause and initialize audio context
function togglePlay() {
    const playBtn = document.getElementById('btn-play');
    const playIcon = `<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>`;
    const pauseIcon = `<svg viewBox="0 0 24 24"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>`;

    if (!audioContext) {
        initAudioContext();
    }

    if (isPlaying) {
        audio.pause();
        playBtn.innerHTML = playIcon;
        isPlaying = false;
    } else {
        // Resume context in case browser suspended it
        if (audioContext && audioContext.state === 'suspended') {
            audioContext.resume();
        }
        audio.play().catch(err => console.error("Audio playback error: ", err));
        playBtn.innerHTML = pauseIcon;
        isPlaying = true;
    }
}

// Initialize Web Audio API
function initAudioContext() {
    try {
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        audioContext = new AudioContextClass();
        analyser = audioContext.createAnalyser();
        analyser.fftSize = 64;
        const bufferLength = analyser.frequencyBinCount;
        dataArray = new Uint8Array(bufferLength);

        const source = audioContext.createMediaElementSource(audio);
        source.connect(analyser);
        analyser.connect(audioContext.destination);
        console.log("Web Audio API successfully initialized.");
    } catch (e) {
        console.warn("Web Audio API not supported in this browser:", e);
    }
}

// Main sync logic
function updateSync(currentTime) {
    let index = -1;
    for (let i = 0; i < STOTRAM_DATA.length; i++) {
        if (currentTime >= STOTRAM_DATA[i].time) {
            index = i;
        } else {
            break;
        }
    }

    if (index !== -1 && index !== activeItemIndex) {
        activeItemIndex = index;
        const item = STOTRAM_DATA[index];

        // 1. Update lyric highlight
        document.querySelectorAll('.lyric-item').forEach(el => el.classList.remove('active'));
        const activeEl = document.getElementById(`lyric-item-${index}`);
        if (activeEl) {
            activeEl.classList.add('active');
            const container = document.getElementById('lyrics-list');
            if (container) {
                const containerHalfHeight = container.clientHeight / 2;
                const elementHalfHeight = activeEl.clientHeight / 2;
                const scrollTarget = activeEl.offsetTop - containerHalfHeight + elementHalfHeight;
                container.scrollTo({
                    top: scrollTarget,
                    behavior: 'smooth'
                });
            }
        }

        // 2. Update Deity Info Panel
        const dTitle = document.getElementById('deity-title');
        const dTrans = document.getElementById('deity-translation');
        const dInfo = document.getElementById('deity-info');
        const aCard = document.getElementById('avarana-card');

        dTitle.textContent = item.text.split('\n')[0]; // first line
        dTrans.textContent = item.translation ? item.translation.split('\n')[0] : '';
        dInfo.textContent = item.isDeity ? `Deity Node: ${item.deityIndex + 1} / 144` : "Chant Section";

        // Update centered lyrics overlay
        const overlayIast = document.getElementById('overlay-iast');
        const overlayEnglish = document.getElementById('overlay-english');
        if (overlayIast && overlayEnglish) {
            overlayIast.innerHTML = item.text.replace(/\n/g, '<br>');
            overlayEnglish.innerHTML = item.translation ? item.translation.replace(/\n/g, '<br>') : '';
        }

        // Update Avarana details card
        const avarana = AVARANA_DATA.find(a => a.index === item.avarana);
        if (avarana) {
            document.getElementById('avarana-name').textContent = avarana.name;
            document.getElementById('avarana-chakra').textContent = avarana.chakra;
            document.getElementById('avarana-description').textContent = avarana.desc;
            
            const tag = document.getElementById('avarana-tag');
            tag.textContent = avarana.yogini;
            tag.style.backgroundColor = avarana.color;
            
            aCard.classList.add('active');
        } else {
            aCard.classList.remove('active');
        }

        // 3. Highlight Node in 3D
        if (item.isDeity && item.deityIndex !== -1) {
            const nodeCoords = meru.highlightNode(item.deityIndex);
            if (nodeCoords) {
                // Point camera lookAt target towards the active deity node with a smooth transition
                lookAtTarget.set(nodeCoords.x * 0.5, nodeCoords.y + 10, nodeCoords.z * 0.5);
            }
        } else {
            meru.clearHighlight();
            
            // Check if it is a Chakresvari name (Group: "Navachakresvari Names")
            if (item.type === "chakresvari") {
                // Find matching Avarana index based on text sequence
                const chakresvariIndex = STOTRAM_DATA.slice(0, index).filter(x => x.type === "chakresvari").length;
                const targetAvarana = chakresvariIndex + 1; // 1 to 9
                console.log(`Highlighting Avarana: ${targetAvarana}`);
                
                // Set camera lookAt target to the height of that Avarana tier
                lookAtTarget.set(0, targetAvarana * 4 + 4, 0);
            } else {
                lookAtTarget.set(0, 20, 0);
            }
        }
    }
}

// Window resizing handler
function onWindowResize() {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
}

// Render loop
function animate() {
    if (isRenderMode) return;
    requestAnimationFrame(animate);

    // Slowly auto-orbit camera
    if (autoOrbit) {
        meru.group.rotation.y += 0.0015;
    }

    // Smoothly pan camera center towards lookAtTarget
    controls.target.lerp(lookAtTarget, 0.04);
    controls.update();

    // Smoothly update lyrics overlay fade
    updateLyricsFade(audio.currentTime);

    // Web Audio visualizer updates
    if (analyser && dataArray && isPlaying) {
        analyser.getByteFrequencyData(dataArray);
        
        // Pass frequency data to reactive Meru shaders/scalings
        meru.animateWithAudio(dataArray);

        // Draw frequency bars in the footer
        drawVisualizer();
    }

    renderer.render(scene, camera);
}


// Draw simple wave spectrum in the bottom bar
function drawVisualizer(customDataArray) {
    if (!vizCtx) return;
    const width = vizCanvas.width;
    const height = vizCanvas.height;
    
    vizCtx.clearRect(0, 0, width, height);
    vizCtx.fillStyle = 'rgba(0, 255, 255, 0.15)';
    
    const activeData = customDataArray || dataArray;
    if (!activeData) return;

    const barWidth = (width / activeData.length) * 1.5;
    let barHeight;
    let x = 0;
    
    for (let i = 0; i < activeData.length; i++) {
        barHeight = (activeData[i] / 255) * height;
        
        vizCtx.fillRect(x, height - barHeight, barWidth - 1, barHeight);
        x += barWidth;
    }
}


// Handle active lyrics overlay opacity changes and 3D Maha Meru scale/fade-in for intro slide
function updateLyricsFade(currentTime) {
    const overlay = document.getElementById('active-lyrics-overlay');
    
    // Compute the fade scale factor for the intro transition
    let fadeScale = 1.0;
    if (currentTime < 10.0) {
        fadeScale = 0.001;
    } else if (currentTime >= 10.0 && currentTime < 13.0) {
        const progress = (currentTime - 10.0) / 3.0;
        fadeScale = 1.0 - Math.pow(1.0 - progress, 3); // Cubic ease-out
    }
    
    // Expose this scale globally so mahameru.js's audio pulsator can multiply by it
    window.meruFadeScale = fadeScale;
    
    if (meru && meru.group) {
        meru.group.scale.set(fadeScale, fadeScale, fadeScale);
    }

    if (overlay) {
        if (currentTime < 10.0) {
            overlay.style.opacity = '1';
            overlay.classList.add('intro-layout');
        } else if (currentTime >= 10.0 && currentTime < 13.0) {
            const progress = (currentTime - 10.0) / 3.0;
            overlay.style.opacity = (1.0 - progress).toFixed(3);
            overlay.classList.add('intro-layout');
        } else {
            overlay.style.opacity = '1';
            overlay.classList.remove('intro-layout');
        }
    }
}


// Initialize on page load
window.addEventListener('load', init);
