.PHONY: run test learn bake benchmark bundle cad verify video
run:
	python -m forge.server
test:
	python -m pytest -q
learn:
	python -m forge.learn
bake:
	python -m forge.robot
	python -m forge.export
benchmark: bake
	python -m forge.benchmark
bundle: benchmark
	npm ci
	npm run build
cad:
	python -m hardware.flexure
	python -m hardware.cad
verify:
	python tools/check_ui.py
video:
	python tools/movie.py
	ffmpeg -loglevel error -y -framerate 10 -i build/frames/%03d.png -pix_fmt yuv420p -crf 17 -movflags +faststart -c:v libx264 docs/recovery.mp4
	ffmpeg -loglevel error -y -framerate 10 -i build/frames/%03d.png -filter_complex "scale=864:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3" docs/recovery.gif
