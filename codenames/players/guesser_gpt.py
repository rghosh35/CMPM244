# from gpt_manager import talk_to_ai, game_rules
# from players.guesser import Guesser


# class AIGuesser(Guesser):

#     def __init__(self):
#         super().__init__()
#         self.num = 0
#         self.conversation_history = [{"role": "system", "content": game_rules},
#                                      {"role": "system", "content": "You are playing the association game 'Codenames' as the red guesser"}]

#     def set_board(self, words):
#         self.words = words

#     def set_clue(self, clue, num):
#         self.clue = clue
#         self.num = num
#         print("The clue is:", clue, num)
#         li = [clue, num]
#         return li

#     def keep_guessing(self):
#         return self.num > 0

#     def get_remaining_options(self):
#         remaining_options = []
#         for i in range(len(self.words)):
#             if self.words[i][0] == '*':
#                 continue
#             remaining_options.append(self.words[i])
#         return remaining_options

#     def get_answer(self):
#         guess = None
#         remaining_options = self.get_remaining_options()
#         while guess is None:
#             prompt = "The remaining words are: " + str(remaining_options) + ". \n"
#             prompt += "The following is the codemaster's clue: " + str(self.clue) + ". \n"
#             prompt += "Provide a guess for one of the remaining words associated with this clue. \n"
#             prompt += "Provide no additional text. \n"
#             # Bonus Prompts
#             # prompt += "Think very carefully about your guess before responding. \n"
#             response = talk_to_ai(self.conversation_history, prompt)
#             if response in self.words:
#                 guess = response
#             else:
#                 print("Warning! Invalid guess: " + response)
#         self.num -= 1
#         return guess
import os
from codenames.gpt_manager import talk_to_ai

MARKER_WORDS = {"RED", "BLUE", "CIVILIAN", "ASSASSIN", "NEUTRAL"}

def _sanitize_words(seq):
    cleaned = []
    for w in seq or []:
        s = str(w).strip()
        # remove asterisks or other simple markup
        s = s.replace("*", "").strip()
        # canonicalize to UPPER (game.py compares with .upper().strip())
        s_up = s.upper()
        # skip color/role markers that aren’t guessable words
        if s_up in MARKER_WORDS or s_up == "":
            continue
        cleaned.append(s_up)
    return cleaned

class AIGuesser:
    def __init__(self, game_state=None, **kwargs):
        self.game_state = game_state
        self.conversation_history = []
        self.words_in_play = []
        self.key_grid = None
        self.current_clue = None
        self.current_num = 0
        self._pending_guesses = []
        self._guesses_made = 0

    def set_game_state(self, *args):
        if len(args) == 1:
            self.game_state = args[0]
            raw_words = getattr(self.game_state, "words_in_play", [])
            self.words_in_play = _sanitize_words(raw_words)
            self.key_grid = getattr(self.game_state, "key_grid", None)
        elif len(args) == 2:
            raw_words, self.key_grid = args
            self.words_in_play = _sanitize_words(raw_words)
        else:
            raise ValueError("Unexpected number of arguments in set_game_state()")

    def set_board(self, words_in_play):
        self.words_in_play = _sanitize_words(words_in_play)

    def set_clue(self, clue, clue_num):
        self.current_clue = clue
        self.current_num = int(clue_num)
        self._pending_guesses = []
        self._guesses_made = 0

    def get_guess(self, clue=None, num=None):
        clue = clue if clue is not None else self.current_clue
        num = int(num) if num is not None else int(self.current_num or 1)

        # ---- MOCK MODE (no API): pick first N real words ----
        if os.getenv("MOCK_GPT") == "1":
            pool = list(self.words_in_play)
            return pool[:num]

        # ---- REAL MODE (if you re-enable API) ----
        board_txt = ", ".join(self.words_in_play)
        prompt = (
            f"You are the guesser in Codenames.\n"
            f"Clue: {clue} ({num}).\n"
            f"Board: {board_txt}\n"
            f"Return exactly {num} guesses as comma-separated words."
        )
        response = talk_to_ai(self.conversation_history, prompt)
        guesses = [w.strip().upper() for w in response.replace(",", " ").split() if w.strip()]
        return guesses[:num]

    def get_answer(self):
        if not self._pending_guesses:
            self._pending_guesses = self.get_guess(self.current_clue, self.current_num)
        if not self._pending_guesses:
            return None
        self._guesses_made += 1
        return self._pending_guesses.pop(0)

    def keep_guessing(self):
        return self._guesses_made < int(self.current_num or 1)
