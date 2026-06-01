find_package(PkgConfig)

PKG_CHECK_MODULES(PC_GR_DOA_ARRAY gnuradio-doa_array)

FIND_PATH(
    GR_DOA_ARRAY_INCLUDE_DIRS
    NAMES gnuradio/doa_array/api.h
    HINTS $ENV{DOA_ARRAY_DIR}/include
        ${PC_DOA_ARRAY_INCLUDEDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/include
          /usr/local/include
          /usr/include
)

FIND_LIBRARY(
    GR_DOA_ARRAY_LIBRARIES
    NAMES gnuradio-doa_array
    HINTS $ENV{DOA_ARRAY_DIR}/lib
        ${PC_DOA_ARRAY_LIBDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/lib
          ${CMAKE_INSTALL_PREFIX}/lib64
          /usr/local/lib
          /usr/local/lib64
          /usr/lib
          /usr/lib64
          )

include("${CMAKE_CURRENT_LIST_DIR}/gnuradio-doa_arrayTarget.cmake")

INCLUDE(FindPackageHandleStandardArgs)
FIND_PACKAGE_HANDLE_STANDARD_ARGS(GR_DOA_ARRAY DEFAULT_MSG GR_DOA_ARRAY_LIBRARIES GR_DOA_ARRAY_INCLUDE_DIRS)
MARK_AS_ADVANCED(GR_DOA_ARRAY_LIBRARIES GR_DOA_ARRAY_INCLUDE_DIRS)
