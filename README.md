# Chess API

A simple Python application which starts a FastAPI server accepting REST requests to create an interface with Stockfish chess engine.
The Stockfish chess engine is available at https://stockfishchess.org/

Currently the API has just one method which receives the current board status (and optionally ELO level and search depth) and returns 

## API Methods
### `POST /analyze`

Analyzes a given chess board state (FEN) and returns the evaluation or best move.

#### Request Body

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `fen` | `string` | Yes | The board position in Forsyth-Edwards Notation (FEN). |
| `depth` | `integer` | No | Search depth for the engine. Defaults to `12` for fast responses (**max `18` on the free tier**). |
| `elo` | `integer` | No | Target Elo rating to simulate (e.g., `1300` for casual, `3100` for grandmaster level). |

#### Example Request

```javascript
const response = await fetch("http://localhost:8000/analyze", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    depth: 12, // Fast response (max 18 on the free tier)
    elo: 1300, // e.g., 1300 for White, 3100 for Black
  }),
});
```

#### Response Body

| Field | Type | Description |
| :--- | :--- | :--- |
| `best_move` | `string \| null` | The engine's chosen move in UCI format (e.g., `"e2e4"`), or `null` if no legal moves exist. |
| `new_fen` | `string` | The updated board position in FEN format after `best_move` is applied. |
| `next_turn` | `string` | Indicates whose turn is next (`"white"` or `"black"`). |
| `evaluation_cp` | `integer \| null` | Position evaluation in centipawns (positive favors White, negative favors Black), or `null` if a forced mate is detected. |
| `mate_in` | `integer \| null` | Number of moves until checkmate (positive if White is mating, negative if Black is mating), or `null` if none. |
| `depth` | `integer \| null` | The actual search depth reached by the engine. |
| `is_game_over` | `boolean` | `true` if the game has ended (checkmate, stalemate, insufficient material, etc.). |
| `is_draw` | `boolean` | `true` if the game ended in a draw. |
| `winner` | `string \| null` | `"white"`, `"black"`, or `null` if the game is ongoing or ended in a draw. |
| `game_over_reason` | `string \| null` | The termination reason (e.g., `"CHECKMATE"`, `"STALEMATE"`), or `null` if the game is ongoing. |
| `elo_used` | `integer` | The actual Elo rating applied by the engine after clamping to supported bounds. |

#### Example Response

```json
{
  "best_move": "e2e4",
  "new_fen": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
  "next_turn": "black",
  "evaluation_cp": 35,
  "mate_in": null,
  "depth": 12,
  "is_game_over": false,
  "is_draw": false,
  "winner": null,
  "game_over_reason": null,
  "elo_used": 1300
}
```

