from urllib import parse

def tryConvertAncientData(gateData,defaultAccessLevel=0):
	convertedData = {
		"type":"stargate",
		"gate_status":0,
		"control_state":-1,
		"gate_info":{
			"address":gateData["addr"],
			"type_code":gateData["group"],
			"open":gateData["locked"], #wtf was past me on when making this sh*t
			"iris_present":gateData["irisPresent"],
			"iris_closed":gateData["irisClose"],
			"name":"Unknown",
			"version":"Unknown",
			"dialed_address":gateData["dialedAddr"],
			"remote_iris":gateData["gdo"],
			"cs_enabled":True, #To enable cs gate list
			"cs_visible":False
		},
		"udhd_info":{
			"version":"REALLY F*CKING OLD [COMPAT]",
			"idc_enabled":gateData["idcEN"],
			"idc_present":True,
			"idc_code":gateData["idcCODE"],
			"websocket_user":"Unknown",
			"timer_text":"TIMER: ",
			"timer_enabled":False,
			"timer_seconds":0,
			"timer_minutes":0
		},
		"session_info":{
			"world_name":"Unknown",
			"host_user":"Unknown",
			"user_count":gateData["playerCount"],
			"user_limit":gateData["playerMax"],
			"is_headless":True, #UDHDs this old are only designed to run on headlesses
			"is_hidden":False,
			"access_level":defaultAccessLevel
		},
		"gate_list":[],
	}
	if gateData["gateStatus"] > 3:
		convertedData["gate_status"] = 3
	else:
		convertedData["gate_status"] = gateData["gateStatus"]
	if "timerText" in gateData:
		convertedData["udhd_info"]["timer_text"] = gateData["timerText"]
	if "sec" in gateData and "min" in gateData:
		convertedData["udhd_info"]["timer_enabled"] = True
		convertedData["udhd_info"]["timer_minutes"] = gateData["min"]
		convertedData["udhd_info"]["timer_seconds"] = gateData["sec"]
	if not gateData["active"]: #another wtf moment here
		convertedData["control_state"] = 0
	elif gateData["cancelable"]:
		convertedData["control_state"] = 1
	elif gateData["closeable"]:
		convertedData["control_state"] = 2
	elif gateData["incoming"]:
		convertedData["control_state"] = 3
	return convertedData

def tryConvertGateData(gateData,defaultAccessLevel=0):
	if not "gateInfo" in gateData:
		gateData["gateInfo"] = {
			"gate_cs_en":True, #To enable cs gate list
			"gate_cs_vis":False,
			"gate_name":"Unknown",
			"gate_version":"Unknown",
			"dhd_version": "OLD",
			"user_name":"Unknown",
			"session_name":"Unknown",
			"host_name":"Unknown",
			"access_level":"Unknown",
		}
	convertedData = {
		"type":"stargate",
		"gate_status":gateData["gateStatus"],
		"control_state":gateData["controlState"],
		"gate_info":{
			"address":gateData["addr"],
			"type_code":gateData["group"],
			"open":gateData["open"],
			"iris_present":gateData["irisPresent"],
			"iris_closed":gateData["irisClose"],
			"name":gateData["gateInfo"]["gate_name"],
			"version":gateData["gateInfo"]["gate_version"],
			"dialed_address":gateData["dialedAddr"],
			"remote_iris":gateData["remoteIris"],
			"cs_enabled":gateData["gateInfo"]["gate_cs_en"],
			"cs_visible":gateData["gateInfo"]["gate_cs_vis"]
		},
		"udhd_info":{
			"version":gateData["gateInfo"]["dhd_version"]+" [COMPAT]",
			"idc_enabled":gateData["idcEN"],
			"idc_present":gateData["idcPresent"],
			"idc_code":gateData["idcCODE"],
			"websocket_user":gateData["gateInfo"]["user_name"],
			"timer_text":"TIMER: ",
			"timer_enabled":False,
			"timer_seconds":0,
			"timer_minutes":0
		},
		"session_info":{
			"world_name":gateData["gateInfo"]["session_name"],
			"host_user":gateData["gateInfo"]["host_name"],
			"user_count":gateData["playerCount"],
			"user_limit":gateData["playerMax"],
			"is_headless":False,
			"is_hidden":False,
			"access_level":defaultAccessLevel
		},
		"gate_list":[],
	}

	if "timerText" in gateData:
		convertedData["udhd_info"]["timer_text"] = gateData["timerText"]
	if "sec" in gateData and "min" in gateData:
		convertedData["udhd_info"]["timer_enabled"] = True
		convertedData["udhd_info"]["timer_minutes"] = gateData["min"]
		convertedData["udhd_info"]["timer_seconds"] = gateData["sec"]
	accessLV = gateData["gateInfo"]["access_level"]
	if accessLV.startswith("Hidden"):
		convertedData["session_info"]["is_hidden"] = True
	if accessLV.endswith("Private"):
		convertedData["session_info"]["access_level"] = 0
	elif accessLV.endswith("LAN"):
		convertedData["session_info"]["access_level"] = 1
	elif accessLV.endswith("Contacts"):
		convertedData["session_info"]["access_level"] = 2
	elif accessLV.endswith("ContactsPlus"):
		convertedData["session_info"]["access_level"] = 3
	elif accessLV.endswith("RegisteredUsers"):
		convertedData["session_info"]["access_level"] = 4
	elif accessLV.endswith("Anyone"):
		convertedData["session_info"]["access_level"] = 5

	return convertedData

def decodeSingleVar(tbl,key):
	if key in tbl:
		tbl[key] = parse.unquote_plus(tbl[key])
	return tbl

def decodeVars(tbl):
	if "gate_info" in tbl:
		gateInfo = tbl["gate_info"]
		gateInfo = decodeSingleVar(gateInfo,"address")
		gateInfo = decodeSingleVar(gateInfo,"type_code")
		gateInfo = decodeSingleVar(gateInfo,"dialed_address")
		gateInfo = decodeSingleVar(gateInfo,"version")
		gateInfo = decodeSingleVar(gateInfo,"name")
		tbl["gate_info"] = gateInfo
	if "udhd_info" in tbl:
		gateInfo = tbl["udhd_info"]
		gateInfo = decodeSingleVar(gateInfo,"idc_code")
		gateInfo = decodeSingleVar(gateInfo,"timer_text")
		gateInfo = decodeSingleVar(gateInfo,"websocket_user")
		gateInfo = decodeSingleVar(gateInfo,"version")
	if "session_info" in tbl:
		gateInfo = tbl["session_info"]
		gateInfo = decodeSingleVar(gateInfo,"world_name")
		gateInfo = decodeSingleVar(gateInfo,"host_user")
		tbl["session_info"] = gateInfo
	if "gate_list" in tbl:
		newlist = []
		for item in tbl["gate_list"]:
			item = decodeSingleVar(item,"gate_address")
			item = decodeSingleVar(item,"gate_code")
			item = decodeSingleVar(item,"gate_name")
			newlist.append(item)
		tbl["gate_list"] = newlist
	return tbl