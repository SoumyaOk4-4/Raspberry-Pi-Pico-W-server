import network
import socket
import json
from time import sleep
import urandom

SSID = "<SSID NAME>"
PASSWORD = "<SSID PASSWORD>"

ADMIN_USER = "admin"
ADMIN_PASS = "<ADMIN PASSWORD>"

sessions = {}

# ---------------- WIFI ----------------
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

while not wlan.isconnected():
    sleep(1)

print("Connected:", wlan.ifconfig())

# ---------------- STORAGE ----------------
def load_data():
    try:
        with open("appointments.json", "r") as f:
            return json.load(f)
    except:
        return []

def save_data(entry):
    data = load_data()
    data.append(entry)
    with open("appointments.json", "w") as f:
        json.dump(data, f)

# ---------------- HTML ----------------
def homepage():
    return """HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=UTF-8\r\n\r\n
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">

<style>
body {
    margin:0;
    font-family:Arial;
    background:#0d1117;
    color:#c9d1d9;
}
.container {
    max-width:600px;
    margin:auto;
    padding:20px;
}
.card {
    background:#161b22;
    padding:20px;
    border-radius:10px;
    border:1px solid #30363d;
}
input, select {
    width:100%;
    padding:10px;
    margin-top:10px;
    background:#0d1117;
    border:1px solid #30363d;
    color:white;
}
button {
    width:100%;
    padding:10px;
    margin-top:15px;
    background:#238636;
    border:none;
    color:white;
}
a { color:#58a6ff; margin-top:10px; display:block; }
</style>
</head>

<body>
<div class="container">
<div class="card">

<h2>Moshi's Form</h2>

<form method="POST" action="/submit">

<select name="topic">
<option>General Tech Issues</option>
<option>Website Development</option>
<option>Cybersecurity</option>
<option>Hardware</option>
<option>Node.js</option>
<option>React</option>
<option>JavaScript</option>
<option>Database</option>
<option>Penetration Testing</option>
</select>

<input name="phone" placeholder="Phone" required>
<input name="email" placeholder="Email" required>

<button>Submit</button>
</form>

<a href="/login">Admin Login</a>

</div>
</div>
</body>
</html>
"""

def login_page():
    return """HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n
<html>
<body style="background:#0d1117;color:white;font-family:Arial;text-align:center;padding-top:100px;">
<h2>Admin Login</h2>

<form method="POST" action="/login">
<input name="user" placeholder="Username"><br><br>
<input name="pass" type="password" placeholder="Password"><br><br>
<button>Login</button>
</form>

</body>
</html>
"""

def admin_page():
    data = load_data()
    rows = ""

    for d in data:
        rows += f"""
        <div style="background:#161b22;padding:15px;margin:10px;border-radius:8px;">
        <b>{d.get('topic')}</b><br>
        {d.get('phone')}<br>
        {d.get('email')}
        </div>
        """

    return f"""HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n
<html>
<body style="background:#0d1117;color:white;font-family:Arial;padding:20px;">

<h2>Admin Panel</h2>
<a href="/logout">Logout</a>

{rows}

</body>
</html>
"""

def success_page():
    return """HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n
<html><body style="background:#0d1117;color:white;text-align:center;padding-top:100px;">
<h3>Submitted</h3>
<a href="/">Back</a>
</body></html>
"""

# ---------------- HELPERS ----------------
def parse_post(body):
    result = {}
    for pair in body.split("&"):
        if "=" in pair:
            k, v = pair.split("=")
            result[k] = v.replace("+", " ")
    return result

def create_session():
    sid = str(urandom.getrandbits(32))
    sessions[sid] = True
    return sid

def is_logged_in(req):
    if "Cookie:" in req:
        try:
            cookie = req.split("Cookie: ")[1].split("\r\n")[0]
            if "session=" in cookie:
                sid = cookie.split("session=")[1].split(";")[0]
                return sid in sessions
        except:
            pass
    return False

# ---------------- SERVER ----------------
addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]

server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(addr)
server.listen(1)

print("Server running...")

while True:
    cl, addr = server.accept()
    req = cl.recv(4096).decode("utf-8", "ignore")

    try:
        path = req.split(" ")[1]
    except:
        path = "/"

    if path == "/":
        response = homepage()

    elif path == "/submit" and "POST" in req:
        body = req.split("\r\n\r\n")[1]
        data = parse_post(body)
        save_data(data)
        response = success_page()

    elif path == "/login" and "POST" not in req:
        response = login_page()

    elif path == "/login" and "POST" in req:
        body = req.split("\r\n\r\n")[1]
        data = parse_post(body)

        if data.get("user") == ADMIN_USER and data.get("pass") == ADMIN_PASS:
            sid = create_session()
            response = f"""HTTP/1.1 302 Found\r
Set-Cookie: session={sid}; Path=/\r
Location: /admin\r
\r
"""
        else:
            response = "HTTP/1.1 401 Unauthorized\r\n\r\nLogin Failed"

    elif path == "/admin":
        if is_logged_in(req):
            response = admin_page()
        else:
            response = "HTTP/1.1 403 Forbidden\r\n\r\nAccess Denied"

    elif path == "/logout":
        response = """HTTP/1.1 302 Found\r
Set-Cookie: session=deleted; Path=/\r
Location: /\r
\r
"""

    else:
        response = "HTTP/1.1 404 Not Found\r\n\r\nNot Found"

    cl.send(response.encode())
    cl.close()
