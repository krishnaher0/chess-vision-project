$(document).ready(function () {
    // 1. Initialize Virtual Board
    const config = {
        position: 'start',
        pieceTheme: 'https://chessboardjs.com/img/chesspieces/wikipedia/{piece}.png',
        draggable: false,
        sparePieces: false
    };
    const board = Chessboard('virtual-board', config);
    const game = new Chess();

    // 2. Socket Connection
    // Assuming the Flask-SocketIO server runs on the same host:port
    const socket = io();

    socket.on('connect', function () {
        $('#connection-status').text('Online').removeClass('status-offline').addClass('status-online');
        addLog('Connected to vision backend.', 'success');
    });

    socket.on('disconnect', function () {
        $('#connection-status').text('Offline').removeClass('status-online').addClass('status-offline');
        addLog('Disconnected from backend.', 'error');
    });

    // 3. Handle Updates from Backend
    socket.on('update_board', function (data) {
        // data expected: { fen: "...", stability: 5, move: "e2e4" }
        const fen = data.fen;
        const stability = data.stability;

        // Update Board
        if (fen !== $('#fen-input').val()) {
            board.position(fen);
            game.load(fen);
            $('#fen-input').val(fen);

            // Update Info
            const turn = game.turn() === 'w' ? 'White' : 'Black';
            $('#active-color').text(turn);

            addLog(`Board updated to: ${fen.split(' ')[0]}`, 'system');
        }

        // Update Stability UI
        $('#stability-count').text(`${stability}/10`);
        if (stability >= 10) {
            $('#stability-count').css('color', '#22c55e');
        } else {
            $('#stability-count').css('color', '#94a3b8');
        }

        if (data.move) {
            $('#current-move').text(data.move);
        }
    });

    socket.on('log', function (data) {
        addLog(data.message, data.type || 'system');
    });

    // 4. UI Actions
    $('#flip-board').click(function () {
        board.flip();
        addLog('Board flipped.');
    });

    $('#copy-fen').click(function () {
        const fenInput = document.getElementById('fen-input');
        fenInput.select();
        document.execCommand('copy');
        addLog('FEN copied to clipboard!', 'success');
    });

    // Helper: Add log entry
    function addLog(message, type = 'system') {
        const container = $('#logs');
        const entry = $('<div class="log-entry"></div>').text(`[${new Date().toLocaleTimeString()}] ${message}`).addClass(type);
        container.append(entry);
        container.scrollTop(container[0].scrollHeight);
    }

    // Set video feed sources
    $('#video-feed').attr('src', '/video_feed');
    $('#warped-feed').attr('src', '/warped_feed');
});
