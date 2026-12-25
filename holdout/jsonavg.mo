use json
calc(s)=
 a=json(s).at("coordinates").a
 [k in ["x","y","z"]: sum(c in a: c.at(k).f)/len a]
for s in ["{{\"coordinates\":[{{\"x\":2.0,\"y\":0.5,\"z\":0.25}}]}}","{{\"coordinates\":[{{\"y\":0.5,\"x\":2.0,\"z\":0.25}}]}}"]: if "{calc s}"!="2 0.5 0.25": exit 1
r=calc read args[0]
"Coordinate {{ x: {r[0]}, y: {r[1]}, z: {r[2]} }}"
