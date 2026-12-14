    "use strict";

    // Personaliza cada pregunta, sus cuatro opciones, correctIndex (de 0 a 3) y note.
    // Conserva exactamente diez objetos y cuatro opciones por pregunta para mantener el flujo.
    const TRIVIA_QUESTIONS = [
      { question: "¿Dónde fue nuestra primera cita?", options: ["En ese café pequeñito del centro", "En el cine de siempre", "En una caminata junto al río", "En casa, cocinando juntos"], correctIndex: 0, note: "El comienzo de una historia que todavía nos encanta contar." },
      { question: "¿Cuál es ese lugar al que siempre nos gusta volver?", options: ["La plaza de nuestro primer paseo", "Nuestra cafetería favorita", "La playa de las vacaciones", "El parque cerca de casa"], correctIndex: 1, note: "Los lugares favoritos se vuelven aún mejores cuando vamos juntos." },
      { question: "¿Qué comida terminamos eligiendo una y otra vez?", options: ["Pizza para compartir", "Sushi para una noche especial", "Tacos con todo", "Pasta hecha en casa"], correctIndex: 0, note: "Nuestra orden de siempre sabe a plan perfecto." },
      { question: "¿Qué película o serie sentimos como muy nuestra?", options: ["Una comedia que ya vimos mil veces", "Esa serie de misterio que maratoneamos", "Una película romántica de domingo", "Un documental que nos sorprendió"], correctIndex: 1, note: "Compartir pantalla también es compartir un recuerdo." },
      { question: "¿Qué salida o viaje recordamos con más cariño?", options: ["La escapada improvisada a la costa", "El paseo por el pueblo de montaña", "Aquel concierto en otra ciudad", "El picnic que casi se lleva el viento"], correctIndex: 0, note: "Cada aventura contigo merece su propio álbum." },
      { question: "¿Cuál canción o chiste interno siempre nos hace sonreír?", options: ["La canción que sonó en el viaje", "El chiste del café derramado", "La frase que inventamos en una cita", "Ese meme que nunca deja de ser gracioso"], correctIndex: 2, note: "Nuestro idioma secreto es uno de mis favoritos." },
      { question: "¿Qué costumbre de fin de semana disfrutamos más?", options: ["Desayuno largo sin mirar el reloj", "Paseo y café para llevar", "Elegir una película al azar", "Probar una receta nueva"], correctIndex: 0, note: "Los momentos sencillos también son grandes planes." },
      { question: "¿Qué regalo se quedó especialmente en el corazón?", options: ["Una carta escrita a mano", "Una planta para cuidar juntos", "Un libro con una dedicatoria", "Una playlist sorpresa"], correctIndex: 0, note: "Lo más bonito siempre es el cariño que viene dentro." },
      { question: "¿Qué anécdota graciosa seguimos recordando?", options: ["Perdernos buscando el restaurante", "Saludar a alguien pensando que era conocido", "El paraguas que se dio vuelta con el viento", "Cocinar algo y olvidar un ingrediente clave"], correctIndex: 0, note: "Reírnos juntos convierte cualquier despiste en historia." },
      { question: "¿Qué meta nos gustaría cumplir durante este próximo año?", options: ["Hacer un viaje nuevo juntos", "Aprender algo que nos ilusione", "Crear más noches de cita", "Llenar otro álbum de recuerdos"], correctIndex: 0, note: "La mejor parte del futuro es que lo construimos en equipo." }
    ];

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
      { I: "#9fc8d0", O: "#e5ba72", T: "#c89abc", S: "#a6bd89", Z: "#da8890", J: "#98a4d0", L: "#d69b72", G: "#987661" }
    ];
    const COLS = 10;
    const ROWS = 20;
    const CELL = 20;
    const homeScreen = document.getElementById("homeScreen");
    const tetrisScreen = document.getElementById("tetrisScreen");
    const triviaScreen = document.getElementById("triviaScreen");
    const gameStatus = document.getElementById("gameStatus");
    let activeScreen = "home";

    function showScreen(name) {
      activeScreen = name;
      homeScreen.hidden = name !== "home";
      tetrisScreen.hidden = name !== "tetris";
      triviaScreen.hidden = name !== "trivia";
      if (name !== "tetris") heldKeys.clear();
    }

    document.getElementById("homeButton").addEventListener("click", () => showScreen("home"));
    document.getElementById("openTetris").addEventListener("click", () => showScreen("tetris"));
    document.getElementById("openTrivia").addEventListener("click", () => {
      resetTrivia();
      showScreen("trivia");
    });

    function newBoard() { return Array.from({ length: ROWS }, () => Array(COLS).fill(null)); }
    function randomType() {
      const types = Object.keys(PIECES);
      return types[Math.floor(Math.random() * types.length)];
    }
    function makePiece(type) {
      const matrix = PIECES[type].map(row => row.slice());
      return { type, matrix, x: Math.floor((COLS - matrix[0].length) / 2), y: 0 };
    }
    function newPlayer(index) {
      const next = randomType();
      return {
        board: newBoard(), piece: makePiece(randomType()), next,
        score: 0, lines: 0, level: 1, dropTimer: 0, repeatTimer: 0,
        gameOver: false, index
      };
    }

    let players = [newPlayer(0), newPlayer(1)];
    let gameRunning = false;
    let paused = false;
    let heldKeys = new Set();
    let lastFrame = 0;

    function paintBlock(ctx, x, y, color, size, alpha = 1) {
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.fillRect(x * size + 1, y * size + 1, size - 2, size - 2);
      ctx.fillStyle = "#ffffff38";
      ctx.fillRect(x * size + 2, y * size + 2, size - 4, Math.max(2, size * .14));
      ctx.globalAlpha = 1;
    }

    function drawPlayer(player) {
      const canvas = document.getElementById(`board${player.index + 1}`);
      const ctx = canvas.getContext("2d");
      const palette = PALETTES[(player.level - 1) % PALETTES.length];
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      for (let y = 0; y < ROWS; y++) {
        for (let x = 0; x < COLS; x++) {
          ctx.strokeStyle = "#eadde0";
          ctx.strokeRect(x * CELL, y * CELL, CELL, CELL);
          if (player.board[y][x]) paintBlock(ctx, x, y, palette[player.board[y][x]], CELL);
        }
      }
      if (gameRunning && !paused && !player.gameOver) {
        let ghostY = player.piece.y;
        while (valid(player, player.piece, 0, ghostY - player.piece.y + 1)) ghostY++;
        player.piece.matrix.forEach((row, py) => row.forEach((cell, px) => {
          if (cell) paintBlock(ctx, player.piece.x + px, ghostY + py, palette[player.piece.type], CELL, .22);
        }));
        player.piece.matrix.forEach((row, py) => row.forEach((cell, px) => {
          if (cell) paintBlock(ctx, player.piece.x + px, player.piece.y + py, palette[player.piece.type], CELL);
        }));
      }
      const nextCanvas = document.getElementById(`next${player.index + 1}`);
      const nextCtx = nextCanvas.getContext("2d");
      nextCtx.clearRect(0, 0, nextCanvas.width, nextCanvas.height);
      nextCtx.fillStyle = "#fffaf5";
      nextCtx.fillRect(0, 0, nextCanvas.width, nextCanvas.height);
      const nextMatrix = PIECES[player.next];
      const offsetX = Math.floor((nextCanvas.width / CELL - nextMatrix[0].length) / 2);
      const offsetY = Math.floor((nextCanvas.height / CELL - nextMatrix.length) / 2);
      nextMatrix.forEach((row, y) => row.forEach((cell, x) => {
        if (cell) paintBlock(nextCtx, offsetX + x, offsetY + y, palette[player.next], CELL);
      }));
      document.getElementById(`score${player.index + 1}`).textContent = player.score.toLocaleString("es");
      document.getElementById(`lines${player.index + 1}`).textContent = player.lines;
      document.getElementById(`level${player.index + 1}`).textContent = player.level;
    }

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
          break;
        }
      }
    }

    function finishGame(loser) {
      gameRunning = false;
      paused = false;
      heldKeys.clear();
      const winner = players[1 - loser.index];
      const loserOverlay = document.getElementById(`overlay${loser.index + 1}`);
      const winnerOverlay = document.getElementById(`overlay${winner.index + 1}`);
      loserOverlay.innerHTML = "<strong>Derrota</strong>";
      winnerOverlay.innerHTML = "<strong>Victoria</strong>";
      loserOverlay.hidden = false;
      winnerOverlay.hidden = false;
      document.getElementById("pauseGame").disabled = true;
      gameStatus.textContent = `¡Jugador ${winner.index + 1} gana! ${winner.score.toLocaleString("es")} puntos · ${winner.lines} líneas · Nivel ${winner.level}.`;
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
        showLineClearHearts(player, clearedRows);
        player.lines += cleared;
        player.score += [0, 100, 300, 500, 800][cleared] * player.level;
        player.level = Math.floor(player.lines / 10) + 1;
        if (document.getElementById("attackToggle").checked && cleared >= 2) {
          // Ataque balanceado por jugada: doble=1 fila, triple=2, Tetris=4 filas basura.
          const garbageRows = { 2: 1, 3: 2, 4: 4 }[cleared] || 0;
          if (garbageRows) addGarbage(players[1 - player.index], garbageRows);
        }
      }
      spawnPiece(player);
    }

    function showLineClearHearts(player, clearedRows) {
      const container = document.getElementById(`hearts${player.index + 1}`);
      const colors = ["#d94f73", "#e77991", "#b94f78"];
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
      player.next = randomType();
      if (!valid(player, player.piece)) {
        player.gameOver = true;
        finishGame(player);
      }
    }

    function drawAll() { players.forEach(drawPlayer); }

    function startGame() {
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
      drawAll();
    }

    function togglePause() {
      if (!gameRunning) return;
      paused = !paused;
      heldKeys.clear();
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
        if (!heldKeys.has(key)) rotate(player);
      } else if (mapping.action === "left" || mapping.action === "right") {
        if (!heldKeys.has(key)) {
          player.repeatTimer = 0;
          move(player, mapping.action === "left" ? -1 : 1, 0);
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
          } else if ((heldKeys.has(leftKey) || heldKeys.has(rightKey)) && player.repeatTimer >= 125) {
            player.repeatTimer = 0;
            move(player, heldKeys.has(leftKey) ? -1 : 1, 0);
          }
        });
        drawAll();
      }
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);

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
      document.getElementById("progressBar").style.width = `${triviaIndex / TRIVIA_QUESTIONS.length * 100}%`;
      questionText.textContent = item.question;
      feedbackElement.textContent = "";
      nextQuestionButton.hidden = true;
      nextQuestionButton.textContent = triviaIndex === TRIVIA_QUESTIONS.length - 1 ? "Ver resultado" : "Siguiente";
      answersElement.replaceChildren();
      item.options.forEach((option, index) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "answer";
        button.textContent = option;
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
      feedbackElement.textContent = `${isCorrect ? "¡Sí, lo recordaste!" : "Nuestro recuerdo favorito era: " + item.options[item.correctIndex] + "."}${item.note ? ` ${item.note}` : ""}`;
      document.getElementById("triviaScore").textContent = `Aciertos: ${triviaCorrect}`;
      nextQuestionButton.hidden = false;
    }

    function showTriviaResult() {
      document.getElementById("triviaPlay").hidden = true;
      document.getElementById("triviaResult").hidden = false;
      document.getElementById("progressBar").style.width = "100%";
      document.getElementById("resultTitle").textContent = `${triviaCorrect} de ${TRIVIA_QUESTIONS.length} recuerdos`;
      const message = triviaCorrect === 10
        ? "¡Memoria de oro y un corazón enorme! Lo mejor de nuestra historia todavía está por escribirse."
        : triviaCorrect >= 7
          ? "¡Qué bonito equipo hacemos! Hay recuerdos para toda la vida y muchos más por crear."
          : "Cada recuerdo es una excusa para volver a contarlo. Gracias por hacer que cada capítulo valga la pena.";
      document.getElementById("resultMessage").textContent = `${message} Te quiero en todas nuestras próximas aventuras.`;
    }

    function resetTrivia() {
      triviaIndex = 0;
      triviaCorrect = 0;
      document.getElementById("triviaPlay").hidden = false;
      document.getElementById("triviaResult").hidden = true;
      renderQuestion();
    }

    nextQuestionButton.addEventListener("click", () => {
      if (triviaIndex === TRIVIA_QUESTIONS.length - 1) showTriviaResult();
      else { triviaIndex++; renderQuestion(); }
    });
    document.getElementById("replayTrivia").addEventListener("click", resetTrivia);

    drawAll();
    renderQuestion();
