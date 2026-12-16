// USC v0.6.0 LightPlugin API. Only loaded in a temporary controller session.
// Tick runs on USC's main thread. Send one Start press through its SDL queue
// after the helper has verified the selected chart, range and Start row.
#include <SDL_events.h>
#include <SDL_joystick.h>
#include <stdio.h>

#define EXPORT __declspec(dllexport)
EXPORT char *GetName(void) { return "PracticeStart"; }
EXPORT int Init(void (*logMessage)(char *)) {
    logMessage("PracticeStart ready");
    return 0;
}
EXPORT int Close(void) { return 0; }
EXPORT void SetButtons(Uint32 buttons) {}
EXPORT void SetLights(Uint8 left, Uint32 pos, Uint8 r, Uint8 g, Uint8 b) {}

static void fail(const char *reason) {
    FILE *file = fopen("practice.events", "a");
    if (file) {
        fprintf(file, "controller-error %s\n", reason);
        fclose(file);
    }
}

EXPORT void Tick(float dt) {
    static int done = 0;
    static float elapsed = 0;
    if (done) return;
    elapsed += dt;
    if (elapsed < 0.04f) return;
    elapsed = 0;
    FILE *request = fopen("practice.start", "r");
    if (!request) return;
    done = 1;
    int button = -1;
    int parsed = fscanf(request, "%d", &button);
    fclose(request);

    // Use only the joystick already opened by USC. Never choose a fallback device.
    SDL_Joystick *pad = NULL;
    for (int i = 0; i < SDL_NumJoysticks(); ++i) {
        SDL_Joystick *candidate = SDL_JoystickFromInstanceID(SDL_JoystickGetDeviceInstanceID(i));
        if (!candidate || !SDL_JoystickGetAttached(candidate)) continue;
        if (pad) {
            fail("Multiple open controllers. Check the device in USC Settings > Input.");
            return;
        }
        pad = candidate;
    }
    if (!pad) {
        fail("USC did not open your controller. Connect it and save Controller to use in USC Settings > Input.");
        return;
    }
    if (parsed != 1 || button < 0 || button > 255 || button >= SDL_JoystickNumButtons(pad)) {
        fail("Bind Start to a controller button in USC Settings > Input.");
        return;
    }
    SDL_Event event = {0};
    event.jbutton.which = SDL_JoystickInstanceID(pad);
    event.jbutton.button = (Uint8)button;
    event.type = SDL_JOYBUTTONDOWN;
    event.jbutton.state = SDL_PRESSED;
    if (SDL_PushEvent(&event) != 1) {
        fail("USC could not press Start.");
        return;
    }
    event.type = SDL_JOYBUTTONUP;
    event.jbutton.state = SDL_RELEASED;
    if (SDL_PushEvent(&event) != 1) fail("USC could not release Start.");
}
