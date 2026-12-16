// Emits os_signpost intervals the way Unreal Engine does on Apple platforms
// with Apple.InstrumentsEvents on: subsystem "com.epicgames.namedevents",
// category "PointsOfInterest", signpost name "NamedEvent", and the event's
// name as the whole message ("%s"). Written for Salvage's tests; it contains
// no engine code.
//
// Three threads named like Unreal's run FRAMES frames each:
//   GameThread      FEngineLoop::Tick > Tick_Engine > UWorld_Tick,
//                   FEngineLoop_UpdateTimeAndHandleMaxTickRate, and a
//                   "Frame Sync Time" event that must not count as a frame
//   RenderThread 0  FDeferredShadingSceneRenderer_Render > InitViews, BasePass,
//                   and FSceneRenderer_RenderShadowDepthMaps, which must not
//                   count as a render frame
//   RHIThread       RHI_Translate twice, RHI_SubmitToGPU
// That is 12 named events per frame.

#include <os/log.h>
#include <os/signpost.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static os_log_t Log;
static int Frames = 60;

static os_signpost_id_t begin(const char *name) {
    os_signpost_id_t id = os_signpost_id_generate(Log);
    os_signpost_interval_begin(Log, id, "NamedEvent", "%s", name);
    return id;
}

static void end(os_signpost_id_t id, const char *name) {
    os_signpost_interval_end(Log, id, "NamedEvent", "%s", name);
}

static void scope(const char *name, useconds_t us) {
    os_signpost_id_t id = begin(name);
    usleep(us);
    end(id, name);
}

static void *game_thread(void *arg) {
    (void)arg;
    pthread_setname_np("GameThread");
    for (int i = 0; i < Frames; i++) {
        os_signpost_id_t tick = begin("FEngineLoop::Tick");
        os_signpost_id_t engine = begin("Tick_Engine");
        scope("UWorld_Tick", 3000);
        end(engine, "Tick_Engine");
        scope("Frame Sync Time", 1000);
        scope("FEngineLoop_UpdateTimeAndHandleMaxTickRate", 8000);
        end(tick, "FEngineLoop::Tick");
    }
    return NULL;
}

static void *render_thread(void *arg) {
    (void)arg;
    pthread_setname_np("RenderThread 0");
    for (int i = 0; i < Frames; i++) {
        os_signpost_id_t render = begin("FDeferredShadingSceneRenderer_Render");
        scope("InitViews", 2000);
        scope("BasePass", 3000);
        end(render, "FDeferredShadingSceneRenderer_Render");
        scope("FSceneRenderer_RenderShadowDepthMaps", 1000);
        usleep(7000);
    }
    return NULL;
}

static void *rhi_thread(void *arg) {
    (void)arg;
    pthread_setname_np("RHIThread");
    for (int i = 0; i < Frames; i++) {
        scope("RHI_Translate", 1500);
        scope("RHI_Translate", 1500);
        scope("RHI_SubmitToGPU", 1000);
        usleep(9000);
    }
    return NULL;
}

int main(int argc, char **argv) {
    if (argc > 1) {
        Frames = atoi(argv[1]);
    }
    Log = os_log_create("com.epicgames.namedevents", "PointsOfInterest");
    // Give the recorder a moment to attach before the first event.
    usleep(500000);
    pthread_t threads[3];
    pthread_create(&threads[0], NULL, game_thread, NULL);
    pthread_create(&threads[1], NULL, render_thread, NULL);
    pthread_create(&threads[2], NULL, rhi_thread, NULL);
    for (int i = 0; i < 3; i++) {
        pthread_join(threads[i], NULL);
    }
    return 0;
}
