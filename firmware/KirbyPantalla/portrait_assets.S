// Asset content SHA256: 8dabedca963faeb8dcce54c503f166a7da6f0f0e761b686dc24bbab9ae94b709
#include "portrait_asset_path.h"
.section .rodata.aubarPortraitData,"a"
.balign 4
.global aubarPortraitData
aubarPortraitData:
.incbin AUBAR_PORTRAIT_DATA_FILE
.size aubarPortraitData, .-aubarPortraitData
