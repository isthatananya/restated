"""Deploy from the repository root with modal deploy api/modal_app.py."""
import modal

app = modal.App("restated")
cache = modal.Volume.from_name("restated-companyfacts",create_if_missing=True)
image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("fastapi[standard]", "requests", "python-dotenv", "lxml", "scikit-learn",
                      "neo4j", "selfgraph @ https://github.com/hydra-db/selfgraph/archive/955879a4f6b8e70c88c21b46302fe44f98877b69.zip")
         .add_local_dir("src/restated", "/root/src/restated", ignore=["**/__pycache__/**","**/*.pyc"])
         .add_local_dir("api", "/root/api", ignore=["**/__pycache__/**","**/*.pyc"])
         .add_local_file("scripts/80_export_static.py","/root/scripts/80_export_static.py")
         .add_local_dir("web/public/data","/root/web/public/data"))


@app.function(image=image, secrets=[modal.Secret.from_name("restated-sec")],
              volumes={"/root/data":cache}, timeout=150, max_containers=1, scaledown_window=60)
@modal.asgi_app()
def service():
    from api.main import app as api
    return api
