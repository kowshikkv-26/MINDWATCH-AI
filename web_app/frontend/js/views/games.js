const GamesView = {
    title: 'Relaxation Games',
    render(container) {
        container.innerHTML = `
            <div style="margin-bottom:var(--space-6);">
                <h1 style="font-size:28px; margin-bottom:4px;">Relaxation Games</h1>
                <p style="color:var(--text-muted);">Take a break and reset your state of mind with these curated mood enhancement games.</p>
            </div>
            
            <div style="display:grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap:20px;">
                <a href="https://tetris.com/play-tetris" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-cubes" style="font-size:48px; color:var(--success); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">Tetris</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Focus & Flow State</span>
                </a>
                <a href="https://sudoku.com" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-border-all" style="font-size:48px; color:var(--info); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">Sudoku</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Logical Grounding</span>
                </a>
                <a href="https://play2048.co" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-th-large" style="font-size:48px; color:var(--warning); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">2048</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Relaxing Math Puzzle</span>
                </a>
                <a href="https://quickdraw.withgoogle.com" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-pencil-alt" style="font-size:48px; color:var(--primary); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">Quick, Draw!</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Lighthearted Doodling</span>
                </a>
                <a href="https://asoftmurmur.com" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-volume-up" style="font-size:48px; color:var(--danger); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">A Soft Murmur</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Ambient Nature Sounds</span>
                </a>
                <a href="https://slither.io" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-worm" style="font-size:48px; color:var(--success); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">Slither.io</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Mindless Fun</span>
                </a>
                <a href="https://www.nytimes.com/games/wordle/index.html" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-font" style="font-size:48px; color:var(--primary); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">Wordle</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Daily Word Puzzle</span>
                </a>
                <a href="http://weavesilk.com/" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-magic" style="font-size:48px; color:var(--info); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">WeaveSilk</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Mesmerizing Digital Art</span>
                </a>
                <a href="https://paveldogreat.github.io/WebGL-Fluid-Simulation/" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-water" style="font-size:48px; color:var(--danger); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">Fluid Simulation</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Relaxing Visual Sandbox</span>
                </a>
                <a href="https://worldofsolitaire.com/" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-layer-group" style="font-size:48px; color:var(--success); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">Solitaire</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Classic Card Game</span>
                </a>
                <a href="https://freepacman.org/" target="_blank" class="card" style="text-decoration:none; display:flex; flex-direction:column; align-items:center; padding:32px 16px; transition:transform 0.2s; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <i class="fas fa-ghost" style="font-size:48px; color:var(--warning); margin-bottom:16px;"></i>
                    <h3 style="color:var(--text-main); margin-bottom:4px;">Pac-Man</h3>
                    <span style="font-size:14px; color:var(--text-muted); text-align:center;">Retro Arcade Fun</span>
                </a>
            </div>
            
            <style>
                .card:hover { transform: translateY(-5px); background: var(--surface-2); }
            </style>
        `;
    }
};
