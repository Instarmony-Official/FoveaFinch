"""Only visible UI navigation coordinates and title/rule transcription, not agent logic."""
DEV=[
 {"name":"Mole Patrol","screen":1,"card":[143,405],"limit":180},
 {"name":"Table Tennis","screen":2,"card":[650,425],"limit":180},
]

VISIBLE_RULES={
 "Mole Patrol":"Click a mole as soon as it pops up. Hit 15 to pass. A click on nothing costs 1. Moles in red hats are friends, and hitting one costs 3.",
 "Table Tennis":"You are the blue bat on the right and you follow the mouse up and down. The edge of the bat gives a sharper angle. First to 5 wins. If the computer gets there first, the score goes back to 0.",
}

FORMAL=[
 {"name":"Mole Patrol","screen":1,"card":[143,405],"limit":180,"stratum":"reaction; development domain"},
 {"name":"Table Tennis","screen":2,"card":[650,425],"limit":180,"stratum":"continuous control; development domain"},
 {"name":"Marble Maze","screen":2,"card":[650,775],"limit":180,"stratum":"spatial; held-out game"},
 {"name":"Control Tower","screen":3,"card":[650,470],"limit":240,"stratum":"dynamic matching / longer multi-target; held-out game"},
]
VISIBLE_RULES.update({
 "Marble Maze":"Hold the arrow keys to tilt the board and let go to level it. Roll the steel ball past the holes into the green goal.",
 "Control Tower":"Drag from a plane to draw its route, and lead it to the circle on the runway of its color. A collision costs 1. Land 10 planes.",
})
