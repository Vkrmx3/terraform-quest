extends HTTPRequest

const BASE := "http://127.0.0.1:8765"
const START_LAUNCHER := "Cannot reach the checker. Start the game launcher: tools\\tasks.cmd play."
const BUSY := "The checker is busy. Wait for the current spell to finish, then try again."

var in_flight := false


func _ready() -> void:
	timeout = 70  # The checker has 60 seconds; allow time to return its diagnostic.
	max_redirects = 0
	body_size_limit = 512 * 1024


func trials() -> Dictionary:
	return await _send("/v1/trials", HTTPClient.METHOD_GET, {})


func fetch_level(level: String, tier: String, veteran := false) -> Dictionary:
	var group := "trials" if veteran else "levels"
	var route := "/v1/%s/%s?tier=%s" % [group, level.uri_encode(), tier.uri_encode()]
	return await _send(route, HTTPClient.METHOD_GET, {})


func fixture_state() -> Dictionary:
	return await _send("/v1/levels/L07/state", HTTPClient.METHOD_GET, {})


func next_hint(level: String, tier: String, cursor: String, veteran := false) -> Dictionary:
	var body := {"tier": tier}
	if not cursor.is_empty():
		body.cursor = cursor
	var route := ("/v1/trials/%s/hints" if veteran else "/v1/hints/%s") % level.uri_encode()
	return await _send(route, HTTPClient.METHOD_POST, body)


func submit(level: String, tier: String, files: Dictionary, veteran := false) -> Dictionary:
	if veteran:
		return await _send(
			"/v1/trials/%s/submissions" % level.uri_encode(),
			HTTPClient.METHOD_POST,
			{"tier": tier, "files": files}
		)
	var body := {"level_id": level, "tier": tier, "files": files}
	return await _send("/v1/submissions", HTTPClient.METHOD_POST, body)


func boss(level: String, action: String, body: Dictionary) -> Dictionary:
	return await _send(
		"/v1/bosses/%s/%s" % [level.uri_encode(), action], HTTPClient.METHOD_POST, body
	)


func placement(action: String, body: Dictionary) -> Dictionary:
	return await _send("/v1/placement/" + action, HTTPClient.METHOD_POST, body)


func _send(route: String, method: int, body: Dictionary) -> Dictionary:
	if in_flight:
		return {"ok": false, "message": BUSY}
	in_flight = true
	var json := "" if method == HTTPClient.METHOD_GET else JSON.stringify(body)
	var err := request(BASE + route, ["Content-Type: application/json"], method, json)
	if err != OK:
		in_flight = false
		return {"ok": false, "message": START_LAUNCHER}
	var response: Array = await request_completed
	in_flight = false
	return decode(response[0], response[1], response[3])


static func decode(result: int, status: int, bytes: PackedByteArray) -> Dictionary:
	if result != HTTPRequest.RESULT_SUCCESS:
		return {"ok": false, "message": START_LAUNCHER}
	var json := JSON.new()
	if json.parse(bytes.get_string_from_utf8()) != OK or not json.data is Dictionary:
		return {"ok": false, "message": "The checker sent an unreadable reply."}
	var body: Dictionary = json.data
	if status == 409 and body.get("code") == "busy":
		return {"ok": false, "message": BUSY}
	if status != 200:
		return {
			"ok": false,
			"message": "Checker (%d): %s" % [status, body.get("message", "Request failed.")]
		}
	return {"ok": true, "data": body}
