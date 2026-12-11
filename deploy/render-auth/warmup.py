"""Keep the Gemini chat pipeline warm inside the container.

First pipeline start after a restart installs node packages and loads
Python nodes, which takes minutes on Render Free's tiny CPU. This
script starts the pipeline at boot (localhost, auth "local") and holds
it running, so a question from the /chat page attaches to the already
running pipeline (useExisting) and answers in seconds.

The Gemini key is never in this file: the pipeline carries the
${ROCKETRIDE_GEMINI_KEY} placeholder, substituted by the engine from
its own environment.
"""
import asyncio
import urllib.request

from rocketride import RocketRideClient

PIPE = {"components":[{"config":{"hideForm":True,"mode":"Source","parameters":{},"type":"chat"},"id":"chat_1","provider":"chat","ui":{"formDataValid":True,"measured":{"height":66,"width":150},"nodeType":"default","position":{"x":20,"y":200}}},{"config":{"custom":{"apikey":"${ROCKETRIDE_GEMINI_KEY}","model":"models/gemini-3.5-flash-lite"},"parameters":{},"profile":"custom"},"id":"llm_gemini_1","input":[{"from":"chat_1","lane":"questions"}],"provider":"llm_gemini","ui":{"formDataValid":True,"measured":{"height":66,"width":150},"nodeType":"default","position":{"x":240,"y":200}}},{"config":{"laneName":"answers"},"id":"response_answers_1","input":[{"from":"llm_gemini_1","lane":"answers"}],"provider":"response_answers","ui":{"formDataValid":True,"measured":{"height":66,"width":150},"nodeType":"default","position":{"x":460,"y":200}}}],"project_id":"7f3a1c9e-2b4d-4e8a-9c1f-5d6e7a8b9c0d","version":1,"viewport":{"x":0,"y":0,"zoom":1}}


def engine_up():
    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:5565/version", timeout=5
        ) as resp:
            return resp.status == 200
    except Exception:
        return False


async def main():
    while not engine_up():
        print("warmup: waiting for engine...", flush=True)
        await asyncio.sleep(10)
    while True:
        try:
            async with RocketRideClient(
                uri="ws://127.0.0.1:5565", auth="local"
            ) as client:
                print("warmup: starting chat pipeline...", flush=True)
                result = await client.use(pipeline=PIPE, use_existing=True)
                token = result["token"]
                print("warmup: pipeline running, holding it warm", flush=True)
                while True:
                    await asyncio.sleep(240)
                    await client.ping(token=token)
        except Exception as exc:  # keep trying; engine may restart
            print(f"warmup: {exc!r}; retrying in 30s", flush=True)
            await asyncio.sleep(30)


if __name__ == "__main__":
    asyncio.run(main())
