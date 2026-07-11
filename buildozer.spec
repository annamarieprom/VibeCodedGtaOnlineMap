[app]
title = GTA Dealers Map
package.name = gtadealersmap
package.domain = org.example

source.dir = .
source.include_exts = py,png,jpg,jpeg,json,kv,atlas

version = 0.1
requirements = python3,kivy,requests,certifi

# Ship your data folder (map image + dealers.json) inside the APK
android.add_assets = data

orientation = portrait
fullscreen = 0

android.permissions = INTERNET

# Reasonable defaults; bump minapi if you hit build issues
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
