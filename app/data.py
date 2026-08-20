"""Static reference data describing the system under test.

This lab is pointed at "Hero's Climb" — the Scratch (.sb3) platformer
game built earlier in this project (Hero, Ground, Platform1, Platform2,
Coin1, Coin2, Enemy, Flag). Edit MODULES to point the lab at a
different application: each entry just needs an id, a display name,
where it lives in the project, a one-paragraph description of the
actual behavior, and a list of hint strings that nudge students toward
good positive / negative / boundary / edge-case test ideas and
requirement statements.
"""

GAME_NAME = "Hero's Climb"
GAME_TAGLINE = "A single-screen 2D platformer built in Scratch 3.0 (.sb3)"

MODULES = [
    {
        "id": "movement",
        "name": "Hero Movement & Controls",
        "sprite": "Hero",
        "location": "Hero script — forever loop, left/right arrow key checks",
        "description": (
            "While the green flag is running, holding the Right Arrow key "
            "changes Hero's x position by +5 per frame; holding Left Arrow "
            "changes it by -5 per frame. Checked every frame inside a single "
            "forever loop — there's no acceleration, friction, or easing, "
            "and no boundary clamp keeping Hero on-stage."
        ),
        "hints": [
            "Holding Right Arrow moves Hero smoothly to the right; Left Arrow moves it left.",
            "Releasing a movement key stops horizontal motion immediately — no coasting or sliding.",
            "Holding both Left and Right Arrow at the same time — what actually happens, and is that the intended behavior?",
            "Pressing arrow keys before clicking the green flag should have no effect.",
            "Moving Hero all the way to the left or right edge of the 480px-wide stage — there's no wall, so what happens if it keeps going?",
        ],
    },
    {
        "id": "physics",
        "name": "Gravity & Jump Physics",
        "sprite": "Hero",
        "location": "Hero script — VY variable, gravity/landing/jump logic",
        "description": (
            "Hero has a sprite-local variable VY (vertical velocity). Every "
            "frame, gravity subtracts 1 from VY, then Hero's y position "
            "changes by VY. Pressing Up Arrow while touching Ground, "
            "Platform1, or Platform2 sets VY to 14 (a jump)."
        ),
        "hints": [
            "Jumping from solid ground reaches a consistent, repeatable height each time.",
            "Pressing Up Arrow while airborne (not touching any platform) — does it wrongly trigger a second jump?",
            "Holding Up Arrow down continuously while standing still — does Hero jump once, or repeatedly bounce the instant it lands?",
            "Jumping while simultaneously holding a movement key — does horizontal motion still apply mid-air?",
            "What is Hero's very first VY value at green-flag click, before gravity has run even once?",
        ],
    },
    {
        "id": "collision",
        "name": "Platform Landing & Collision",
        "sprite": "Ground / Platform1 / Platform2",
        "location": "Hero script — landing check (touching + repeat-until snap-to-surface)",
        "description": (
            "Ground spans the bottom of the stage; Platform1 and Platform2 "
            "float above it. When Hero is falling (VY < 0) and touches any "
            "of the three, a repeat-until loop nudges Hero up 1px at a time "
            "until it's no longer touching, then VY resets to 0 — landing "
            "Hero exactly on top of the surface."
        ),
        "hints": [
            "Landing squarely on Platform1 or Platform2 from above stops the fall exactly on the surface, without sinking in.",
            "Running off the horizontal edge of a platform — Hero should start falling the instant it's no longer supported.",
            "Jumping up and hitting the *underside* of a platform from below — does Hero collide oddly, stick, or pass through partway?",
            "Landing precisely on the seam where two platforms are close together, or where Ground meets the stage edge.",
            "Landing at very high VY (e.g. after falling a long distance) — does the 1px-at-a-time snap-up ever visibly glitch or skip?",
        ],
    },
    {
        "id": "coins",
        "name": "Coin Collection & Scoring",
        "sprite": "Coin1 / Coin2",
        "location": "Coin scripts — forever loop, touching Hero → +1 Score, hide",
        "description": (
            "Coin1 sits on Platform1, Coin2 on Platform2. Each coin's own "
            "script checks every frame whether it's touching Hero; on first "
            "contact it increments the global Score variable by 1, hides "
            "itself, and stops its own script so it can't fire again."
        ),
        "hints": [
            "Score is exactly 0 at green-flag click, before any coin is collected.",
            "Touching a coin increases Score by exactly 1, and the coin disappears immediately.",
            "Once a coin is hidden, can revisiting its old location increase Score again?",
            "Touching a coin from the side vs. landing on top of it vs. jumping through it from below.",
            "Collecting both coins in either order — does Score end at the same value (2) either way?",
        ],
    },
    {
        "id": "enemy",
        "name": "Enemy Patrol & Collision",
        "sprite": "Enemy",
        "location": "Enemy script — forever loop, dir variable, x-position bounds",
        "description": (
            "Enemy patrols back and forth along Ground between x = -190 and "
            "x = 190 at 3px per frame, using a local 'dir' variable that "
            "flips between 1 and -1 at each boundary. In Hero's own script, "
            "touching Enemy resets Hero's position to (-200, 0) and VY to 0."
        ),
        "hints": [
            "Enemy correctly reverses direction right at x = 190 and right at x = -190, not before or after.",
            "Touching Enemy resets Hero to the start position regardless of where on-screen the collision happened.",
            "Can Hero safely jump over Enemy without triggering a 'touching' collision?",
            "Colliding with Enemy while mid-jump (airborne) vs. while standing on the ground — same reset behavior either way?",
            "Does a collision reset Score, or only Hero's position/VY? Is that the intended design?",
        ],
    },
    {
        "id": "goal",
        "name": "Goal Flag & Win Condition",
        "sprite": "Flag",
        "location": "Flag script — forever loop, touching Hero → say + stop all",
        "description": (
            "The Flag sprite sits at the far right of the level. Its script "
            "checks every frame whether it's touching Hero; on contact it "
            "displays 'You reached the goal! You win!' for 2 seconds, then "
            "runs 'stop all', halting every script in the project."
        ),
        "hints": [
            "Reaching the flag with 0 coins collected still triggers the win message — is a minimum Score meant to be required?",
            "After 'stop all' fires, do the arrow keys still move Hero, or is control genuinely locked out?",
            "Touching the flag from below or the side vs. landing on top of it — does the win still trigger consistently?",
            "Can the win message be triggered a second time by touching the flag again before the 2 seconds elapse?",
            "Is there any way to reach the Flag's x position without first passing Enemy's patrol range?",
        ],
    },
]

MODULES_BY_ID = {m["id"]: m for m in MODULES}

# ---- Test Case Ledger vocab ----
TEST_TYPES = ["Positive", "Negative", "Boundary", "Timing", "UI/UX"]
PRIORITIES = ["Medium", "High", "Low"]
STATUSES = ["Not Run", "Pass", "Fail", "Blocked"]

# ---- Requirements Ledger vocab ----
REQ_TYPES = ["Functional", "Non-Functional", "Constraint"]
REQ_MOSCOW = ["Must have", "Should have", "Could have", "Won't have (this version)"]
REQ_MOSCOW_CLASS = {
    "Must have": "must",
    "Should have": "should",
    "Could have": "could",
    "Won't have (this version)": "wont",
}
