import base64
import os
from pathlib import Path

root = Path(__file__).resolve().parent.parent
workspace = Path(os.environ.get("GITHUB_WORKSPACE", root))
android = workspace / "src" / "android"
gradle = android / "app" / "build.gradle.kts"
keystore_path = workspace / "paperkit-upload.p12"

keystore_b64 = os.environ["KEYSTORE_BASE64"].strip()
keystore_path.write_bytes(base64.b64decode(keystore_b64))

props = (
    f"storePassword={os.environ['KEYSTORE_PASSWORD']}\n"
    f"keyPassword={os.environ['KEY_PASSWORD']}\n"
    f"keyAlias={os.environ['KEY_ALIAS']}\n"
    f"storeFile={keystore_path}\n"
)
(android / "key.properties").write_text(props)

s = gradle.read_text()

if "keystoreProperties" not in s:
    header = "import java.io.FileInputStream\nimport java.util.Properties\n\n"
    s = header + s

    loader = (
        "val keystoreProperties = Properties()\n"
        "val keystorePropertiesFile = rootProject.file(\"key.properties\")\n"
        "if (keystorePropertiesFile.exists()) {\n"
        "    keystoreProperties.load(FileInputStream(keystorePropertiesFile))\n"
        "}\n\n"
        "android {\n"
    )
    s = s.replace("android {\n", loader, 1)

    signing = (
        "    signingConfigs {\n"
        "        create(\"release\") {\n"
        "            keyAlias = keystoreProperties[\"keyAlias\"] as String\n"
        "            keyPassword = keystoreProperties[\"keyPassword\"] as String\n"
        "            storeFile = file(keystoreProperties[\"storeFile\"] as String)\n"
        "            storePassword = keystoreProperties[\"storePassword\"] as String\n"
        "        }\n"
        "    }\n\n"
        "    buildTypes {\n"
    )
    s = s.replace("    buildTypes {\n", signing, 1)
    s = s.replace('signingConfig = signingConfigs.getByName("debug")',
                  'signingConfig = signingConfigs.getByName("release")')
    gradle.write_text(s)

print("Signing configured.")
