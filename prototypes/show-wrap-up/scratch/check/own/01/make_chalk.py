import sys; sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\setup\layers"); sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\setup")
if __name__ == "__main__":
    import layer_01 as L
    v = L.chalk_track(); print(len(v), "frames;", int((v > 1.0).sum()), "with writing")
