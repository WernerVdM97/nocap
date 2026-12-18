"""Generated transcripts (JSON lines) for the fixtures. Everything here is synthetic."""
import json

# Each message is (input, cache_creation, cache_read, output).
DEFAULT_MESSAGES = [(1200, 4000, 30000, 350), (200, 0, 36000, 800), (150, 0, 38000, 640),
                    (90, 0, 41000, 120), (310, 2500, 41500, 900), (60, 0, 44000, 410)]


def _usage(msg):
  i, cc, cr, o = msg
  return {"input_tokens": i, "cache_creation_input_tokens": cc, "cache_read_input_tokens": cr,
          "output_tokens": o, "output_tokens_details": {"thinking_tokens": o // 2}}


def lines(messages=DEFAULT_MESSAGES, dup=True, ultra=None):
  """Rows of a transcript. `dup` writes each response as two content-block lines with one
  message id, as Claude Code does; `ultra` is None, "enter", "exit" or "enter_exit"."""
  out = []
  for n, msg in enumerate(messages):
    out.append({"type": "user", "message": {"role": "user", "content": "request %d" % n}})
    mid = "msg_%06d" % n
    for part in range(2 if dup else 1):
      out.append({"type": "assistant", "message": {"id": mid, "role": "assistant",
                  "content": [{"type": "text", "text": "part %d" % part}],
                  "usage": _usage(msg)}})
    if n == 1 and ultra in ("enter", "enter_exit"):
      out.append({"type": "attachment", "attachment": {"type": "ultra_effort_enter"}})
    if n == 3 and ultra in ("exit", "enter_exit"):
      out.append({"type": "attachment", "attachment": {"type": "ultra_effort_exit"}})
  return out


def write(path, spec):
  """Write the transcript described by `spec` (the keyword arguments of `lines`)."""
  with open(path, "w") as f:
    for row in lines(**spec):
      f.write(json.dumps(row, separators=(",", ":")) + "\n")


def write_sized(path, target_bytes):
  """A transcript of about `target_bytes`, for the benchmark."""
  row = lambda n: json.dumps({"type": "assistant", "message": {
    "id": "msg_%08d" % n, "role": "assistant", "content": [{"type": "text", "text": "x" * 900}],
    "usage": _usage((120 + n % 50, 0, 30000 + n, 300 + n % 90))}}, separators=(",", ":")) + "\n"
  n = 0
  size = 0
  with open(path, "w") as f:
    while size < target_bytes:
      line = row(n)
      f.write(line)
      size += len(line)
      n += 1
