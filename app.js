    "use strict";

    // Cambio aquí las preguntas, opciones, respuesta correcta y nota para personalizar la trivia.
    // correctIndex empieza en 0; cada pregunta puede tener la cantidad de opciones que quiera.
    const TRIVIA_QUESTIONS = [
      { question: "¿Cuándo nos vimos por primera vez?", options: ["19 de oct de 2024", "21 de oct de 2024", "19 de oct de 2025", "14 de oct de 2024"], correctIndex: 0, note: "Esta es la pregunta más complicada para vos porque sos malísima para las fechas." },
      { question: "¿Qué fue lo primero que compartimos?", options: ["Pulseritas", "Llaveros", "Anillos"], correctIndex: 0, note: "Las pulseritas que me regalaste el 14/02/2024, un regalo hermoso que usamos por más de un año." },
      { question: "¿Cómo se llamó nuestra primera mascota juntos?", options: ["Machi", "Liam", "Loan", "Gojo"], correctIndex: 1, note: "Lo gracioso es que están todos muertos." },
      { question: "¿Cuál fue la primera peli que fuimos a ver al cine?", options: ["ChainsawMan Reze", "Cómo entrenar a tu dragón", "Obsesión", "Toy Story 5"], correctIndex: 1, note: "Fuimos a ver Cómo entrenar a tu dragón, ¿me aceptás la cita para ir a ver la 2?" },
      { question: "¿Cuál fue la primera serie/anime que vimos juntos?", options: ["Hikaru", "Boticaria", "Arcane"], correctIndex: 2, note: "La primera serie que vimos fue Arcane, ¿no te parece loco? Con lo que odiamos el LoL, somos re gordos." },
      { question: "¿Quién mandó el primer mensaje?", options: ["Yo", "Vos"], correctIndex: 1, note: "El primer mensaje lo mandaste vos, mi vida, lo mejor que me pasó en la vida." },
      { question: "¿Cuál es nuestro sticker más usado?", options: ["Carita amarilla sonriente con corazones", "Chibi blanco de ojos enormes", "Chibi pixelado blanco y negro", "STK-20241110-WA0009.webp"], images: ["./Analisis - Chat de WhatsApp con anii 💞/stickers_top/01_STK-20250310-WA0012.png", "./Analisis - Chat de WhatsApp con anii 💞/stickers_top/02_STK-20250130-WA0003.png", "./Analisis - Chat de WhatsApp con anii 💞/stickers_top/03_STK-20251121-WA0002.png", "./Analisis - Chat de WhatsApp con anii 💞/stickers_top/04_STK-20241110-WA0009.png"], correctIndex: 0, note: "El sticker más usado es por diferencia la bolita amarilla con corazones, re loco, ¿no? Lo usé casi siempre yo encima; habla mucho de lo trolo que soy como persona." },
      { question: "¿Quién ama más al otro?", options: ["Yo", "Vos"], correctIndex: 0, incorrectNote: "Yo te amo más, mi amor.", correctNote: "Ganaste los premios, preciosa." }
    ];

    // Piezas, colores y tamaño de los tableros.
    const PIECES = {
      I: [[1, 1, 1, 1]],
      O: [[1, 1], [1, 1]],
      T: [[0, 1, 0], [1, 1, 1]],
      S: [[0, 1, 1], [1, 1, 0]],
      Z: [[1, 1, 0], [0, 1, 1]],
      J: [[1, 0, 0], [1, 1, 1]],
      L: [[0, 0, 1], [1, 1, 1]]
    };
    const PALETTES = [
      { I: "#b9dce0", O: "#e7c86d", T: "#bc8ebd", S: "#a9c891", Z: "#d98a92", J: "#8da9ce", L: "#e4a775", G: "#9d7c6d" },
      { I: "#a9d1c5", O: "#edbd77", T: "#d49aaf", S: "#c5c986", Z: "#d98279", J: "#9b9ac9", L: "#d7a76c", G: "#a17e70" },
      { I: "#c3a9d8", O: "#e7c57f", T: "#d888a0", S: "#9ec6b1", Z: "#d77983", J: "#8caeca", L: "#e4a578", G: "#947564" },
      { I: "#9fc8d0", O: "#e5ba72", T: "#c89abc", S: "#a6bd89", Z: "#da8890", J: "#98a4d0", L: "#d69b72", G: "#987661" },
      { I: "#bad0cf", O: "#f0c088", T: "#c5a2c6", S: "#a4cba5", Z: "#e08a85", J: "#91a6d1", L: "#dda079", G: "#9d7c6d" }
    ];
    const LEVEL_PALETTES = PALETTES.slice(1);
    const RETRO_PALETTE = {
      I: "#756918", O: "#b49a3b", T: "#463313", S: "#8b9125",
      Z: "#6d5422", J: "#32250d", L: "#a77a31", G: "#514114"
    };
    const COLS = 10;
    const ROWS = 20;
    const CELL = 20;
    const PLAYER_NAMES = ["Anu", "Agu"];
    // Reproduzco la pista local y genero las melodías originales y los efectos en el navegador.
    const MUSIC_TRACKS = {
      tetris: {
        label: "Tema de Tetris (Korobeiniki)",
        sources: [
          { src: "Musica/tetris-korobeiniki.ogg", type: "audio/ogg" },
          { src: "Musica/tetris-korobeiniki.mp3", type: "audio/mpeg" }
        ]
      },
      brisa: {
        label: "Brisa tranquila",
        bpm: 58,
        bars: [
          { chord: [48, 55, 59, 64], melody: [[72, 0, 1.5], [76, 2, 1.5]] },
          { chord: [45, 52, 55, 60], melody: [[79, 0, 1], [76, 1.5, 1.25], [72, 3, .8]] },
          { chord: [41, 48, 52, 57], melody: [[77, .5, 1.5], [76, 2.5, 1]] },
          { chord: [43, 50, 54, 59], melody: [[74, 0, 1.5], [71, 2, 1], [67, 3.25, .6]] }
        ]
      },
      atardecer: {
        label: "Atardecer sereno",
        bpm: 54,
        bars: [
          { chord: [38, 45, 53, 60], melody: [[74, 0, 1.5], [77, 2, 1.5]] },
          { chord: [34, 41, 50, 57], melody: [[77, 0, 1], [74, 1.5, 1.25], [72, 3, .8]] },
          { chord: [41, 48, 52, 57], melody: [[69, .5, 1.5], [72, 2.5, 1]] },
          { chord: [36, 43, 50, 55], melody: [[74, 0, 1.5], [72, 2, 1], [67, 3.25, .6]] }
        ]
      }
    };
    const SOUND_EFFECTS = {
      move: [{ frequency: 392, duration: .045, waveform: "square", volume: .012 }],
      rotate: [{ frequency: 587, duration: .08, waveform: "triangle", volume: .025 }],
      lock: [{ frequency: 196, duration: .1, waveform: "triangle", volume: .03 }],
      line: [
        { frequency: 523, duration: .12, delay: 0 },
        { frequency: 659, duration: .12, delay: .09 },
        { frequency: 784, duration: .18, delay: .18 }
      ],
      gameOver: [
        { frequency: 392, duration: .16, delay: 0 },
        { frequency: 330, duration: .18, delay: .12 },
        { frequency: 262, duration: .25, delay: .25 }
      ]
    };
    // Elementos de la página y estado compartido.
    const accessScreen = document.getElementById("accessScreen");
    const accessForm = document.getElementById("accessForm");
    const accessPassword = document.getElementById("accessPassword");
    const accessError = document.getElementById("accessError");
    const homeScreen = document.getElementById("homeScreen");
    const tetrisScreen = document.getElementById("tetrisScreen");
    const triviaScreen = document.getElementById("triviaScreen");
    const homeButton = document.getElementById("homeButton");
    const themeToggle = document.getElementById("themeToggle");
    const gameStatus = document.getElementById("gameStatus");
    const musicTrackSelector = document.getElementById("musicTrack");
    const soundEffectsToggle = document.getElementById("soundEffectsToggle");
    const musicPlayer = document.getElementById("backgroundMusic");
    const photoCascade = document.getElementById("photoCascade");
    const photoPreview = document.getElementById("photoPreview");
    const previewPhoto = document.getElementById("previewPhoto");
    const photoCaption = document.getElementById("photoCaption");
    const ACCESS_SESSION_KEY = "sesion";
    const LEGACY_ACCESS_SESSION_KEY = "anuAgusAccessGranted";
    const hasSavedAccess = sessionStorage.getItem(ACCESS_SESSION_KEY) === "291226"
      || sessionStorage.getItem(LEGACY_ACCESS_SESSION_KEY) === "291226";
    if (hasSavedAccess && sessionStorage.getItem(ACCESS_SESSION_KEY) !== "291226") {
      sessionStorage.setItem(ACCESS_SESSION_KEY, "291226");
      sessionStorage.removeItem(LEGACY_ACCESS_SESSION_KEY);
    }
    let activeScreen = hasSavedAccess ? "home" : "access";
    let audioContext = null;
    let musicRequestId = 0;
    let generatedMusicTimer = null;
    const generatedMusicSources = new Set();
    let audioWarningShown = false;
    let remainingPhotos = [];
    let photoSpawnTimer = null;
    const canvasTheme = { board: "#fff", grid: "#eadde0", preview: "#fffaf5", highlight: "#ffffff38" };

    function syncCanvasTheme() {
      const styles = window.getComputedStyle(document.body);
      canvasTheme.board = styles.getPropertyValue("--board-bg").trim();
      canvasTheme.grid = styles.getPropertyValue("--board-grid").trim();
      canvasTheme.preview = styles.getPropertyValue("--next-bg").trim();
      canvasTheme.highlight = styles.getPropertyValue("--block-highlight").trim();
    }

    function setTheme(useRetroTheme) {
      if (useRetroTheme) document.body.dataset.theme = "retro";
      else delete document.body.dataset.theme;
      themeToggle.setAttribute("aria-pressed", String(useRetroTheme));
      themeToggle.textContent = useRetroTheme ? "Estética: HxH" : "Estética: clásica";
      themeToggle.title = useRetroTheme ? "Activar estética clásica" : "Activar estética HxH";
      syncCanvasTheme();
      drawAll();
    }

    function toggleTheme() {
      setTheme(document.body.dataset.theme !== "retro");
    }

    themeToggle.addEventListener("click", toggleTheme);
    syncCanvasTheme();

    // Cambia de sección y mantiene la música y las fotos sincronizadas.
    function showScreen(name) {
      activeScreen = name;
      accessScreen.hidden = name !== "access";
      homeScreen.hidden = name !== "home";
      tetrisScreen.hidden = name !== "tetris";
      triviaScreen.hidden = name !== "trivia";
      homeButton.hidden = name === "access";
      themeToggle.hidden = name !== "tetris";
      if (name === "tetris" && document.body.dataset.theme !== "retro") setTheme(true);
      else if (name !== "tetris" && document.body.dataset.theme === "retro") setTheme(false);
      if (name !== "tetris") heldKeys.clear();
      syncMusic();
      if (name === "home" || name === "trivia") {
        photoCascade.classList.toggle("photo-cascade-subtle", name === "trivia");
        startPhotoCascade();
      } else {
        stopPhotoCascade();
      }
    }

    accessForm.addEventListener("submit", event => {
      event.preventDefault();
      if (accessPassword.value !== "291226") {
        accessError.textContent = "La contraseña no es correcta.";
        accessPassword.select();
        return;
      }
      try {
        sessionStorage.setItem(ACCESS_SESSION_KEY, "291226");
      } catch (error) {
        console.error("No pude guardar el acceso para esta sesión.", error);
        accessError.textContent = "No se pudo guardar el acceso. Volvé a intentarlo.";
        return;
      }
      accessError.textContent = "";
      accessPassword.value = "";
      showScreen("home");
    });

    homeButton.addEventListener("click", () => showScreen("home"));
    document.getElementById("openTetris").addEventListener("click", () => showScreen("tetris"));
    document.getElementById("openTrivia").addEventListener("click", () => {
      resetTrivia();
      showScreen("trivia");
    });
    document.getElementById("openStatistics").addEventListener("click", () => {
      window.location.assign("estadisticas.html");
    });

    // Reproduce música y efectos de sonido.
    function getAudioContext() {
      if (!window.AudioContext) {
        if (!audioWarningShown) {
          gameStatus.textContent = "Este navegador no permite reproducir audio.";
          audioWarningShown = true;
        }
        return null;
      }
      if (!audioContext) audioContext = new window.AudioContext();
      if (audioContext.state === "suspended") {
        audioContext.resume().catch(error => {
          console.error("No pude activar el audio del juego:", error);
          gameStatus.textContent = "No pude activar el audio del juego.";
        });
      }
      return audioContext;
    }

    function playTone(context, frequency, duration, waveform, volume, delay = 0) {
      const startAt = context.currentTime + delay;
      const oscillator = context.createOscillator();
      const gain = context.createGain();
      oscillator.type = waveform;
      oscillator.frequency.setValueAtTime(frequency, startAt);
      gain.gain.setValueAtTime(volume, startAt);
      gain.gain.exponentialRampToValueAtTime(.001, startAt + duration);
      oscillator.connect(gain);
      gain.connect(context.destination);
      oscillator.start(startAt);
      oscillator.stop(startAt + duration);
    }

    function playMusicNote(context, midiNote, startAt, duration, volume, waveform) {
      const oscillator = context.createOscillator();
      const gain = context.createGain();
      const release = Math.min(.6, duration / 3);
      oscillator.type = waveform;
      oscillator.frequency.setValueAtTime(440 * 2 ** ((midiNote - 69) / 12), startAt);
      gain.gain.setValueAtTime(.0001, startAt);
      gain.gain.exponentialRampToValueAtTime(volume, startAt + Math.min(.08, duration / 4));
      gain.gain.setValueAtTime(volume, startAt + duration - release);
      gain.gain.exponentialRampToValueAtTime(.0001, startAt + duration);
      oscillator.connect(gain);
      gain.connect(context.destination);
      oscillator.onended = () => {
        generatedMusicSources.delete(oscillator);
        oscillator.disconnect();
        gain.disconnect();
      };
      generatedMusicSources.add(oscillator);
      oscillator.start(startAt);
      oscillator.stop(startAt + duration);
    }

    function playGeneratedMusic(track, requestId) {
      const context = getAudioContext();
      if (!context) return;
      const beatDuration = 60 / track.bpm;
      const barDuration = beatDuration * 4;
      let barIndex = 0;

      function playBar() {
        if (requestId !== musicRequestId) return;
        const startAt = context.currentTime + .1;
        const bar = track.bars[barIndex];
        bar.chord.forEach(note => playMusicNote(context, note, startAt, barDuration, .009, "sine"));
        bar.melody.forEach(([note, beat, duration]) => {
          playMusicNote(context, note, startAt + beat * beatDuration, duration * beatDuration, .026, "triangle");
        });
        barIndex = (barIndex + 1) % track.bars.length;
        generatedMusicTimer = window.setTimeout(playBar, barDuration * 1000);
      }

      playBar();
    }

    function playSoundEffect(name) {
      if (!soundEffectsToggle.checked) return;
      const context = getAudioContext();
      if (!context) return;
      SOUND_EFFECTS[name].forEach(note => {
        playTone(context, note.frequency, note.duration, note.waveform || "square", note.volume || .025, note.delay || 0);
      });
    }

    function stopMusic() {
      musicRequestId++;
      if (generatedMusicTimer !== null) {
        window.clearTimeout(generatedMusicTimer);
        generatedMusicTimer = null;
      }
      generatedMusicSources.forEach(source => source.stop());
      generatedMusicSources.clear();
      musicPlayer.pause();
      musicPlayer.replaceChildren();
      musicPlayer.removeAttribute("src");
      musicPlayer.load();
    }

    function syncMusic() {
      stopMusic();
      const track = MUSIC_TRACKS[musicTrackSelector.value];
      if (!track || !gameRunning || paused || activeScreen !== "tetris") return;
      const requestId = musicRequestId;
      if (track.bars) {
        playGeneratedMusic(track, requestId);
        return;
      }
      track.sources.forEach(sourceInfo => {
        const source = document.createElement("source");
        source.src = sourceInfo.src;
        source.type = sourceInfo.type;
        musicPlayer.append(source);
      });
      musicPlayer.volume = .35;
      musicPlayer.load();
      const playRequest = musicPlayer.play();
      if (playRequest) {
        playRequest.catch(error => {
          if (requestId !== musicRequestId || error.name === "AbortError") return;
          console.error(`No pude reproducir ${track.label}:`, error);
          gameStatus.textContent = `No pude reproducir ${track.label}.`;
        });
      }
    }

    // Elige fotos y las muestra en una cascada de fondo.
    function nextPhoto() {
      if (!remainingPhotos.length) {
        remainingPhotos = PHOTO_FILES.slice();
        for (let index = remainingPhotos.length - 1; index > 0; index--) {
          const swapIndex = Math.floor(Math.random() * (index + 1));
          [remainingPhotos[index], remainingPhotos[swapIndex]] = [remainingPhotos[swapIndex], remainingPhotos[index]];
        }
      }
      return remainingPhotos.pop();
    }

    // Saco la fecha del nombre para que cada foto lleve su propio recuerdo.
    function photoDateFromName(photoName) {
      const compactDate = photoName.match(/(?:^|[^\d])((?:19|20)\d{2})(\d{2})(\d{2})(?=[^\d]|$)/);
      const separatedDate = photoName.match(/(?:^|[^\d])((?:19|20)\d{2})[-_](\d{2})[-_](\d{2})(?=[^\d]|$)/);
      const dayFirstDate = photoName.match(/(?:^|[^\d])(\d{2})[-_](\d{2})[-_](\d{2,4})(?=[^\d]|$)/);
      let year;
      let month;
      let day;
      if (compactDate) [, year, month, day] = compactDate;
      else if (separatedDate) [, year, month, day] = separatedDate;
      else if (dayFirstDate) {
        [, day, month, year] = dayFirstDate;
        if (year.length === 2) year = `20${year}`;
      } else return "";

      const date = new Date(Number(year), Number(month) - 1, Number(day));
      if (date.getFullYear() !== Number(year) || date.getMonth() !== Number(month) - 1 || date.getDate() !== Number(day)) {
        return "";
      }
      return new Intl.DateTimeFormat("es-AR", { day: "2-digit", month: "2-digit", year: "numeric" }).format(date);
    }

    function openPhotoPreview(photo) {
      photoCascade.classList.add("photo-cascade-paused");
      previewPhoto.src = photo.src;
      previewPhoto.alt = photo.dataset.photoName;
      photoCaption.textContent = photo.dataset.photoCaption;
      photoPreview.showModal();
    }

    function spawnFallingPhoto() {
      if ((activeScreen !== "home" && activeScreen !== "trivia") || photoCascade.hidden) {
        photoSpawnTimer = null;
        return;
      }
      if (!PHOTO_FILES.length) {
        console.error("No encontré imágenes para la cascada de la portada.");
        photoSpawnTimer = null;
        return;
      }
      if (photoCascade.childElementCount < 14) {
        const photoPath = nextPhoto();
        const photoName = photoPath.split("/").pop();
        const dateCaption = photoDateFromName(photoName);
        const photo = document.createElement("button");
        const image = document.createElement("img");
        const caption = document.createElement("span");
        const width = Math.min(105, Math.max(58, window.innerWidth * (.075 + Math.random() * .025)));
        const height = width * (.72 + Math.random() * .5);
        const cardWidth = width + 14;
        const cardHeight = height + 31;
        const startingRotation = Math.random() * 36 - 18;
        photo.type = "button";
        photo.className = "falling-photo";
        photo.setAttribute("aria-label", `Abrir foto ${dateCaption || photoName}`);
        photo.dataset.photoName = photoName;
        photo.dataset.photoCaption = dateCaption;
        photo.draggable = false;
        image.className = "falling-photo-image";
        image.alt = "";
        image.dataset.photoName = photoName;
        image.dataset.photoCaption = dateCaption;
        caption.className = "falling-photo-date";
        caption.textContent = dateCaption;
        photo.append(image, caption);
        photo.style.width = `${cardWidth}px`;
        photo.style.height = `${cardHeight}px`;
        photo.style.left = `${Math.random() * Math.max(0, window.innerWidth - cardWidth)}px`;
        photo.style.top = `${-cardHeight - Math.random() * 120}px`;
        photo.style.setProperty("--fall-duration", `${18 + Math.random() * 10}s`);
        photo.style.setProperty("--fall-distance", `${window.innerHeight + cardHeight + 200}px`);
        photo.style.setProperty("--start-rotation", `${startingRotation}deg`);
        photo.style.setProperty("--end-rotation", `${startingRotation + Math.random() * 48 - 24}deg`);
        photo.style.animationPlayState = "paused";
        image.addEventListener("load", () => {
          photo.style.animationPlayState = photoCascade.classList.contains("photo-cascade-paused") ? "paused" : "running";
        }, { once: true });
        image.addEventListener("error", () => {
          console.error(`No pude cargar la foto ${photoPath}.`);
          photo.remove();
        }, { once: true });
        photo.addEventListener("click", () => openPhotoPreview(image));
        photo.addEventListener("animationend", () => photo.remove(), { once: true });
        image.src = photoPath;
        photoCascade.append(photo);
      }
      photoSpawnTimer = window.setTimeout(spawnFallingPhoto, 700 + Math.random() * 600);
    }

    function startPhotoCascade() {
      photoCascade.hidden = false;
      if (photoSpawnTimer === null) spawnFallingPhoto();
    }

    function stopPhotoCascade() {
      photoCascade.hidden = true;
      if (photoSpawnTimer !== null) {
        window.clearTimeout(photoSpawnTimer);
        photoSpawnTimer = null;
      }
    }

    document.getElementById("closePhotoPreview").addEventListener("click", () => photoPreview.close());
    photoPreview.addEventListener("close", () => photoCascade.classList.remove("photo-cascade-paused"));
    photoPreview.addEventListener("click", event => {
      if (event.target === photoPreview) photoPreview.close();
    });

    // Crea tableros, piezas y datos iniciales de cada jugadora.
    function newBoard() { return Array.from({ length: ROWS }, () => Array(COLS).fill(null)); }
    let pieceSequence = [];
    function nextPieceType(player) {
      while (pieceSequence.length <= player.pieceIndex) {
        const bag = Object.keys(PIECES);
        for (let index = bag.length - 1; index > 0; index--) {
          const swapIndex = Math.floor(Math.random() * (index + 1));
          [bag[index], bag[swapIndex]] = [bag[swapIndex], bag[index]];
        }
        pieceSequence.push(...bag);
      }
      return pieceSequence[player.pieceIndex++];
    }
    function makePiece(type) {
      const matrix = PIECES[type].map(row => row.slice());
      return { type, matrix, x: Math.floor((COLS - matrix[0].length) / 2), y: 0 };
    }
    function newPlayer(index) {
      const player = {
        board: newBoard(), pieceIndex: 0, piece: null, next: null,
        score: 0, lines: 0, level: 1, dropTimer: 0, repeatTimer: 0,
        gameOver: false, index
      };
      player.piece = makePiece(nextPieceType(player));
      player.next = nextPieceType(player);
      return player;
    }

    let players = [newPlayer(0), newPlayer(1)];
    let gameRunning = false;
    let paused = false;
    let heldKeys = new Set();
    let lastFrame = 0;

    // Dibuja cada pieza y la vista previa de la siguiente.
    function paintBlock(ctx, x, y, color, size, alpha = 1) {
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.fillRect(x * size + 1, y * size + 1, size - 2, size - 2);
      ctx.fillStyle = canvasTheme.highlight;
      ctx.fillRect(x * size + 2, y * size + 2, size - 4, Math.max(2, size * .14));
      if (document.body.dataset.theme === "retro") {
        ctx.strokeStyle = "#2b200a";
        ctx.lineWidth = 1;
        ctx.strokeRect(x * size + 1.5, y * size + 1.5, size - 3, size - 3);
      }
      ctx.globalAlpha = 1;
    }

    function drawPlayer(player) {
      const canvas = document.getElementById(`board${player.index + 1}`);
      const ctx = canvas.getContext("2d");
      const isRetroTheme = document.body.dataset.theme === "retro";
      const levelPalette = isRetroTheme ? RETRO_PALETTE : LEVEL_PALETTES[(player.level - 1) % LEVEL_PALETTES.length];
      const originalPiecePalette = isRetroTheme ? RETRO_PALETTE : PALETTES[0];
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = canvasTheme.board;
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      for (let y = 0; y < ROWS; y++) {
        for (let x = 0; x < COLS; x++) {
          ctx.strokeStyle = canvasTheme.grid;
          ctx.strokeRect(x * CELL, y * CELL, CELL, CELL);
          if (player.board[y][x]) paintBlock(ctx, x, y, levelPalette[player.board[y][x]], CELL);
        }
      }
      if (gameRunning && !paused && !player.gameOver) {
        let ghostY = player.piece.y;
        const ghostOpacity = isRetroTheme ? .4 : .22;
        while (valid(player, player.piece, 0, ghostY - player.piece.y + 1)) ghostY++;
        player.piece.matrix.forEach((row, py) => row.forEach((cell, px) => {
          if (cell) paintBlock(ctx, player.piece.x + px, ghostY + py, originalPiecePalette[player.piece.type], CELL, ghostOpacity);
        }));
        player.piece.matrix.forEach((row, py) => row.forEach((cell, px) => {
          if (cell) paintBlock(ctx, player.piece.x + px, player.piece.y + py, originalPiecePalette[player.piece.type], CELL);
        }));
      }
      const nextCanvas = document.getElementById(`next${player.index + 1}`);
      const nextCtx = nextCanvas.getContext("2d");
      nextCtx.clearRect(0, 0, nextCanvas.width, nextCanvas.height);
      nextCtx.fillStyle = canvasTheme.preview;
      nextCtx.fillRect(0, 0, nextCanvas.width, nextCanvas.height);
      const nextMatrix = PIECES[player.next];
      // Centro la vista previa en píxeles para alinear bien todas las piezas.
      const offsetX = (nextCanvas.width - nextMatrix[0].length * CELL) / 2 / CELL;
      const offsetY = (nextCanvas.height - nextMatrix.length * CELL) / 2 / CELL;
      nextMatrix.forEach((row, y) => row.forEach((cell, x) => {
        if (cell) paintBlock(nextCtx, offsetX + x, offsetY + y, levelPalette[player.next], CELL);
      }));
      document.getElementById(`score${player.index + 1}`).textContent = player.score.toLocaleString("es");
      document.getElementById(`lines${player.index + 1}`).textContent = player.lines;
      document.getElementById(`level${player.index + 1}`).textContent = player.level;
    }

    // Comprueba, mueve y rota las piezas.
    function valid(player, piece, dx = 0, dy = 0, matrix = piece.matrix) {
      return matrix.every((row, y) => row.every((cell, x) => {
        if (!cell) return true;
        const px = piece.x + x + dx;
        const py = piece.y + y + dy;
        return px >= 0 && px < COLS && py < ROWS && (py < 0 || !player.board[py][px]);
      }));
    }

    function move(player, dx, dy) {
      if (valid(player, player.piece, dx, dy)) {
        player.piece.x += dx;
        player.piece.y += dy;
        return true;
      }
      return false;
    }

    function rotateMatrix(matrix) {
      return matrix[0].map((_, x) => matrix.map(row => row[x]).reverse());
    }

    function rotate(player) {
      const rotated = rotateMatrix(player.piece.matrix);
      for (const kick of [0, -1, 1, -2, 2]) {
        if (valid(player, player.piece, kick, 0, rotated)) {
          player.piece.x += kick;
          player.piece.matrix = rotated;
          return true;
        }
      }
      return false;
    }

    // Resuelve el final de partida y las filas completadas.
    function finishGame(loser) {
      const otherPlayer = players[1 - loser.index];
      const bothPlayersLost = otherPlayer.gameOver;
      heldKeys.clear();
      playSoundEffect("gameOver");
      const loserOverlay = document.getElementById(`overlay${loser.index + 1}`);
      loserOverlay.innerHTML = "<strong>Derrota</strong>";
      loserOverlay.hidden = false;
      if (bothPlayersLost) {
        gameRunning = false;
        paused = false;
        syncMusic();
        const otherOverlay = document.getElementById(`overlay${otherPlayer.index + 1}`);
        otherOverlay.innerHTML = "<strong>Derrota</strong>";
        otherOverlay.hidden = false;
        document.getElementById("pauseGame").disabled = true;
        gameStatus.textContent = "Las dos partidas terminaron. Reinicien para jugar otra vez.";
      } else {
        gameStatus.textContent = `${PLAYER_NAMES[loser.index]} perdió. ${PLAYER_NAMES[otherPlayer.index]} sigue jugando.`;
      }
      drawAll();
    }

    function lockPiece(player) {
      player.piece.matrix.forEach((row, y) => row.forEach((cell, x) => {
        if (!cell) return;
        const boardY = player.piece.y + y;
        if (boardY < 0) {
          player.gameOver = true;
          return;
        }
        player.board[boardY][player.piece.x + x] = player.piece.type;
      }));
      if (player.gameOver) {
        finishGame(player);
        return;
      }
      const clearedRows = [];
      player.board = player.board.filter((row, rowIndex) => {
        if (row.every(Boolean)) { clearedRows.push(rowIndex); return false; }
        return true;
      });
      while (player.board.length < ROWS) player.board.unshift(Array(COLS).fill(null));
      const cleared = clearedRows.length;
      if (cleared) {
        playSoundEffect("line");
        // Primero hago brillar los bordes de las filas y, al terminar, aparecen los corazones.
        showLineClearEffect(player, clearedRows);
        player.lines += cleared;
        player.score += [0, 100, 300, 500, 800][cleared] * player.level;
        player.level = Math.floor(player.lines / 10) + 1;
        if (document.getElementById("attackToggle").checked && cleared >= 2) {
          // Ataque balanceado por jugada: doble=1 fila, triple=2, Tetris=4 filas basura.
          const garbageRows = { 2: 1, 3: 2, 4: 4 }[cleared] || 0;
          if (garbageRows) addGarbage(players[1 - player.index], garbageRows);
        }
      } else playSoundEffect("lock");
      spawnPiece(player);
    }

    // Muestra los efectos de luz y corazones al borrar filas.
    function showLineClearEffect(player, clearedRows) {
      const container = document.getElementById(`hearts${player.index + 1}`);
      let completedFlashes = 0;
      clearedRows.forEach(row => {
        const flash = document.createElement("span");
        flash.className = "line-clear-flash";
        flash.style.top = `${row / ROWS * 100}%`;
        flash.addEventListener("animationend", () => {
          flash.remove();
          completedFlashes++;
          if (completedFlashes === clearedRows.length) showLineClearHearts(player, clearedRows);
        }, { once: true });
        container.append(flash);
      });
    }

    function showLineClearHearts(player, clearedRows) {
      const container = document.getElementById(`hearts${player.index + 1}`);
      const colors = document.body.dataset.theme === "retro"
        ? ["#ead6a1", "#d7c187", "#f3e5c4"]
        : ["#d94f73", "#e77991", "#b94f78"];
      clearedRows.forEach(row => {
        for (let i = 0; i < 4; i++) {
          const heart = document.createElement("span");
          heart.className = "heart-particle";
          heart.textContent = "♥";
          heart.style.left = `${12 + Math.random() * 76}%`;
          heart.style.top = `${(row + .5) / ROWS * 100}%`;
          heart.style.color = colors[Math.floor(Math.random() * colors.length)];
          heart.style.setProperty("--heart-size", `${12 + Math.random() * 10}px`);
          heart.style.setProperty("--heart-drift", `${Math.random() * 48 - 24}px`);
          heart.style.setProperty("--heart-rotation", `${Math.random() * 50 - 25}deg`);
          heart.style.animationDelay = `${Math.random() * .15}s`;
          container.append(heart);
          window.setTimeout(() => heart.remove(), 1500);
        }
      });
    }

    function addGarbage(player, count) {
      for (let i = 0; i < count; i++) {
        if (player.board[0].some(Boolean)) {
          player.gameOver = true;
          finishGame(player);
          return;
        }
        player.board.shift();
        const hole = Math.floor(Math.random() * COLS);
        const row = Array(COLS).fill("G");
        row[hole] = null;
        player.board.push(row);
      }
    }

    function spawnPiece(player) {
      player.piece = makePiece(player.next);
      player.next = nextPieceType(player);
      if (!valid(player, player.piece)) {
        player.gameOver = true;
        finishGame(player);
      }
    }

    function drawAll() { players.forEach(drawPlayer); }

    // Inicia, pausa y controla la partida.
    function startGame() {
      pieceSequence = [];
      players = [newPlayer(0), newPlayer(1)];
      gameRunning = true;
      paused = false;
      heldKeys.clear();
      document.querySelectorAll(".line-clear-hearts").forEach(container => container.replaceChildren());
      document.getElementById("startGame").disabled = true;
      document.getElementById("restartGame").disabled = false;
      document.getElementById("pauseGame").disabled = false;
      document.getElementById("pauseGame").textContent = "Pausar";
      document.getElementById("overlay1").hidden = true;
      document.getElementById("overlay2").hidden = true;
      gameStatus.textContent = "";
      if (soundEffectsToggle.checked) getAudioContext();
      syncMusic();
      drawAll();
    }

    function togglePause() {
      if (!gameRunning) return;
      paused = !paused;
      heldKeys.clear();
      syncMusic();
      document.getElementById("pauseGame").textContent = paused ? "Continuar" : "Pausar";
      if (paused) {
        [1, 2].forEach(id => {
          const overlay = document.getElementById(`overlay${id}`);
          overlay.innerHTML = "<strong>Pausada</strong>";
          overlay.hidden = false;
        });
        gameStatus.textContent = "Partida en pausa.";
      } else {
        document.getElementById("overlay1").hidden = true;
        document.getElementById("overlay2").hidden = true;
        gameStatus.textContent = "";
      }
      drawAll();
    }

    document.getElementById("startGame").addEventListener("click", startGame);
    document.getElementById("restartGame").addEventListener("click", startGame);
    document.getElementById("pauseGame").addEventListener("click", togglePause);
    musicTrackSelector.addEventListener("change", syncMusic);
    soundEffectsToggle.addEventListener("change", () => {
      if (soundEffectsToggle.checked && gameRunning && activeScreen === "tetris") getAudioContext();
    });

    // Asigna teclas y actualiza el juego en cada fotograma.
    const keyActions = {
      KeyA: { player: 0, action: "left" }, KeyD: { player: 0, action: "right" },
      KeyS: { player: 0, action: "down" }, KeyW: { player: 0, action: "rotate" },
      ArrowLeft: { player: 1, action: "left" }, ArrowRight: { player: 1, action: "right" },
      ArrowDown: { player: 1, action: "down" }, ArrowUp: { player: 1, action: "rotate" }
    };

    window.addEventListener("keydown", event => {
      const mapping = keyActions[event.code];
      if (!mapping) return;
      if (activeScreen !== "tetris") return;
      event.preventDefault();
      if (!gameRunning || paused) return;
      const key = event.code;
      const player = players[mapping.player];
      if (player.gameOver) return;
      if (mapping.action === "rotate") {
        if (!heldKeys.has(key) && rotate(player)) playSoundEffect("rotate");
      } else if (mapping.action === "left" || mapping.action === "right") {
        if (!heldKeys.has(key)) {
          player.repeatTimer = 0;
          if (move(player, mapping.action === "left" ? -1 : 1, 0)) playSoundEffect("move");
        }
      } else if (!heldKeys.has(key)) {
        player.repeatTimer = 0;
      }
      heldKeys.add(key);
      drawAll();
    });
    window.addEventListener("keyup", event => heldKeys.delete(event.code));
    window.addEventListener("blur", () => heldKeys.clear());

    function frame(timestamp) {
      const delta = Math.min(timestamp - (lastFrame || timestamp), 100);
      lastFrame = timestamp;
      if (gameRunning && !paused && activeScreen === "tetris") {
        players.forEach(player => {
          if (!gameRunning || player.gameOver) return;
          player.dropTimer += delta;
          player.repeatTimer += delta;
          const interval = Math.max(85, 800 * Math.pow(.82, player.level - 1));
          if (player.dropTimer >= interval) {
            player.dropTimer = 0;
            if (!move(player, 0, 1)) lockPiece(player);
          }
          const leftKey = player.index === 0 ? "KeyA" : "ArrowLeft";
          const rightKey = player.index === 0 ? "KeyD" : "ArrowRight";
          const downKey = player.index === 0 ? "KeyS" : "ArrowDown";
          if (heldKeys.has(downKey) && player.repeatTimer >= 65) {
            player.repeatTimer = 0;
            if (!move(player, 0, 1)) lockPiece(player);
            else playSoundEffect("move");
          } else if ((heldKeys.has(leftKey) || heldKeys.has(rightKey)) && player.repeatTimer >= 125) {
            player.repeatTimer = 0;
            if (move(player, heldKeys.has(leftKey) ? -1 : 1, 0)) playSoundEffect("move");
          }
        });
        drawAll();
      }
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);

    // Controla las preguntas, respuestas y el resultado final.
    let triviaIndex = 0;
    let triviaCorrect = 0;
    let hasAnswered = false;
    const questionText = document.getElementById("questionText");
    const answersElement = document.getElementById("answers");
    const feedbackElement = document.getElementById("feedback");
    const nextQuestionButton = document.getElementById("nextQuestion");

    function renderQuestion() {
      const item = TRIVIA_QUESTIONS[triviaIndex];
      hasAnswered = false;
      document.getElementById("questionCount").textContent = `Pregunta ${triviaIndex + 1} de ${TRIVIA_QUESTIONS.length}`;
      document.getElementById("triviaScore").textContent = `Aciertos: ${triviaCorrect}`;
      const progress = (triviaIndex + 1) / TRIVIA_QUESTIONS.length * 100;
      document.getElementById("progressBar").style.width = `${progress}%`;
      document.getElementById("progressTrack").setAttribute("aria-valuenow", String(triviaIndex + 1));
      questionText.textContent = item.question;
      feedbackElement.textContent = "";
      nextQuestionButton.hidden = true;
      nextQuestionButton.textContent = triviaIndex === TRIVIA_QUESTIONS.length - 1 ? "Ver resultado" : "Siguiente";
      answersElement.replaceChildren();
      item.options.forEach((option, index) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "answer";
        if (item.images?.[index]) {
          const image = document.createElement("img");
          image.className = "answer-sticker-image";
          image.src = item.images[index];
          image.alt = "";
          image.setAttribute("aria-hidden", "true");
          const label = document.createElement("span");
          label.textContent = option;
          button.classList.add("answer-with-image");
          button.append(image, label);
        } else {
          button.textContent = option;
        }
        button.addEventListener("click", () => answerQuestion(index));
        answersElement.append(button);
      });
    }

    function answerQuestion(selectedIndex) {
      if (hasAnswered) return;
      hasAnswered = true;
      const item = TRIVIA_QUESTIONS[triviaIndex];
      const isCorrect = selectedIndex === item.correctIndex;
      if (isCorrect) triviaCorrect++;
      [...answersElement.children].forEach((button, index) => {
        button.disabled = true;
        if (index === item.correctIndex) button.classList.add("correct");
        else if (index === selectedIndex) button.classList.add("incorrect");
      });
      feedbackElement.textContent = isCorrect
        ? (item.correctNote || item.note)
        : (item.incorrectNote || item.note);
      document.getElementById("triviaScore").textContent = `Aciertos: ${triviaCorrect}`;
      nextQuestionButton.hidden = false;
    }

    function showTriviaResult() {
      document.getElementById("triviaPlay").hidden = true;
      document.getElementById("triviaResult").hidden = false;
      document.getElementById("triviaTitle").hidden = true;
      document.getElementById("progressBar").style.width = "100%";
      document.getElementById("progressTrack").setAttribute("aria-valuenow", String(TRIVIA_QUESTIONS.length));
      document.getElementById("resultTitle").textContent = `${triviaCorrect} de ${TRIVIA_QUESTIONS.length}`;
      const message = triviaCorrect <= 3
        ? "re pichi mi amor"
        : triviaCorrect <= 7
          ? "Yo te amo mas"
          : "Gracias por estos dos años hermosos mi amor, sos lo mejor q me paso y lo voy a decir toda la vida, nada alcanza para lo feliz que me haces cada dia, lo mucho q me haces reir y los momentos q me haces vivir. Sos lo mejor que me pudo haber pasado y se que vamos a estar juntos toda la vida.\n\nespero te hayan gustado los regalitos ♥";
      document.getElementById("resultMessage").textContent = message;
    }

    function resetTrivia() {
      triviaIndex = 0;
      triviaCorrect = 0;
      document.getElementById("triviaPlay").hidden = false;
      document.getElementById("triviaResult").hidden = true;
      document.getElementById("triviaTitle").hidden = false;
      renderQuestion();
    }

    nextQuestionButton.addEventListener("click", () => {
      if (triviaIndex === TRIVIA_QUESTIONS.length - 1) showTriviaResult();
      else { triviaIndex++; renderQuestion(); }
    });
    document.getElementById("replayTrivia").addEventListener("click", resetTrivia);

    drawAll();
    renderQuestion();
    if (activeScreen === "home") showScreen("home");
    else stopPhotoCascade();
