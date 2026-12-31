#pragma once

namespace FredWoodland
{
#if UE_BUILD_DEVELOPMENT && PLATFORM_WINDOWS && !WITH_EDITOR
    void Startup();
    void Shutdown();
#else
    inline void Startup() {}
    inline void Shutdown() {}
#endif
}
