cmake_minimum_required(VERSION 3.27.1)

include(${WORKSPACE}/sdk/cmake/common.cmake)

sdk_project(secure_amp_plc)

set(SL ${CMAKE_CURRENT_SOURCE_DIR}/src/sl)
set(SHADOW ${CMAKE_CURRENT_SOURCE_DIR}/../../firmware/shadow_runtime)
target_sources(${PROJECT_NAME} PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/src/application/hart0/e51.c
        ${CMAKE_CURRENT_SOURCE_DIR}/src/application/hart1/u54_1.c
        ${CMAKE_CURRENT_SOURCE_DIR}/src/application/hart2/u54_2.c
        ${CMAKE_CURRENT_SOURCE_DIR}/src/application/hart3/u54_3.c
        ${CMAKE_CURRENT_SOURCE_DIR}/src/application/hart4/u54_4.c
        ${SL}/codec.c ${SL}/controller.c ${SL}/guard.c ${SL}/monocypher.c ${SL}/monocypher-ed25519.c
        ${SHADOW}/shadow.c ${SL}/update.c
        ${CMAKE_CURRENT_SOURCE_DIR}/src/application/stress.c
)
set_source_files_properties(${SL}/codec.c ${SL}/controller.c ${SL}/guard.c ${SL}/monocypher.c ${SL}/monocypher-ed25519.c
        ${SHADOW}/shadow.c ${SL}/update.c
        ${CMAKE_CURRENT_SOURCE_DIR}/src/application/hart1/u54_1.c
        PROPERTIES COMPILE_OPTIONS "-O2;-fno-math-errno;-ffp-contract=off")

target_include_directories(${PROJECT_NAME} PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/src/application/
    ${SL}
    ${SHADOW}
)


set_source_files_properties(${CMAKE_CURRENT_SOURCE_DIR}/src/application/stress.c PROPERTIES COMPILE_OPTIONS "-O2")
