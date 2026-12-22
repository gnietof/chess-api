from contextlib import asynccontextmanager
import asyncio
from typing import Optional
import chess
import chess.engine
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import dotenv_values

config = dotenv_values(".env")
engine = None
engine_lock = asyncio.Lock()

@asynccontextmanager
async def lifespan(app: FastAPI):
    global engine
    _, engine = await chess.engine.popen_uci(config["ENGINE_PATH"])
    await engine.configure({"Threads": 2, "Hash": 128})
    yield
    await engine.quit()

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",   
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class FenRequest(BaseModel):
    fen: str
    time_limit: float = 0.2  # seconds per analysis
    elo: Optional[int] = None

@app.post("/analyze")
async def analyze_position(req: FenRequest):
    try:
        board = chess.Board(req.fen)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid FEN string")

    if board.is_game_over():
        return {
            "best_move": None,
            "new_fen": board.fen(),
            "next_turn": "white" if board.turn == chess.WHITE else "black",
            "evaluation_cp": None,
            "mate_in": 0 if board.is_checkmate() else None,
            "depth": 0,
            **get_game_status(board),
            "elo_used": req.elo if req.elo is not None else "max",
        }    

    async with engine_lock:
        if req.elo is not None:
            min_elo = engine.options["UCI_Elo"].min
            max_elo = engine.options["UCI_Elo"].max
            clamped_elo = max(min_elo, min(max_elo, req.elo))
            await engine.configure({
                "UCI_LimitStrength": True,
                "UCI_Elo": clamped_elo,
            })
        else:
            clamped_elo = "max"
            await engine.configure({"UCI_LimitStrength": False})
        
        result = await engine.play(
            board, 
            chess.engine.Limit(time=req.time_limit),
            info = chess.engine.INFO_SCORE | chess.engine.INFO_BASIC
        )
    
    best_move = result.move

    score_obj = result.info.get("score") if result.info else None

    evaluation_cp = None
    mate_in = None
    if score_obj is not None:
        white_score = score_obj.white()
        evaluation_cp = white_score.score(mate_score=10000)
        mate_in = white_score.mate()

    new_fen = None
    if best_move:
        board.push(best_move)
        new_fen = board.fen()

    next_turn = "white" if board.turn == chess.WHITE else "black"

    return {
        "best_move": best_move.uci() if best_move else None,
        "new_fen": new_fen,
        "next_turn": next_turn,
        "evaluation_cp": evaluation_cp,
        "mate_in": mate_in,
        "depth": result.info.get("depth") if result.info else None,
        **get_game_status(board),
        "elo_used": clamped_elo,
    }

def get_game_status(board: chess.Board) -> dict:
    outcome = board.outcome(claim_draw=True)
    if outcome is None:
        return {
            "is_game_over": False,
            "is_draw": False,
            "winner": None,
            "game_over_reason": None,
        }

    if outcome.winner == chess.WHITE:
        winner = "white"
    elif outcome.winner == chess.BLACK:
        winner = "black"
    else:
        winner = "draw"

    return {
        "is_game_over": True,
        "is_draw": outcome.winner is None,
        "winner": winner,  # "white", "black", "draw", or None if ongoing
        "game_over_reason": outcome.termination.name.lower(),
    }

