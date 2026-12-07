/**
  ******************************************************************************
  * @file    main.c
  * @brief   实验二：4x4 矩阵键盘驱动
  * @note    STM32F103C8T6 + 1.8 寸 ST7735S（竖屏 128x160，软件 SPI）
  *          TFT : CLK=PB9  SDA=PB8  RS=PB7  RST=PB6  CS=PB5
  *          KEY : 行 PA7~PA4（KEY8~KEY5），列 PB11/PB10/PB1/PB0（KEY4~KEY1）
  *          16 个按键从左到右、从上到下依次为
  *          7  3  B  F / 6 2 A E / 5 1 9 D / 4 0 8 C
  *          屏幕上只显示当前按下的键，不显示其余按键
  *          本文件编码：GB2312（Keil 默认 ANSI），请勿另存为 UTF-8
  ******************************************************************************
  */

#include "stm32f10x.h"
#include "delay.h"
#include "tft.h"
#include "key.h"

/*------------------------------- UI layout ---------------------------------*/
#define HEADER_H        28      /* 标题栏高度，姓名/学号固定显示 */
#define KEY_ZOOM        4       /* 键值放大倍数：8x16 -> 32x64 */
#define KEY_X           48      /* 键值水平居中：(128 - 8*4) / 2 */
#define KEY_Y           62      /* 键值竖直居中：标题栏下方 131 px 的正中 */

#define HEADER_COLOR    BLUE

/* 0~9 白色，A~F 黄色 */
static u16 UI_KeyColor(char ch)
{
    return (ch <= '9') ? WHITE : YELLOW;
}

/* Top area: fixed name and student ID */
static void UI_ShowHeader(void)
{
    LCD_Fill(0, 0, LCD_W - 1, HEADER_H - 1, HEADER_COLOR);
    LCD_DrawLine(0, HEADER_H, LCD_W - 1, HEADER_H, GRAY);

    LCD_ShowChinese(6, 1, CYAN, HEADER_COLOR, "姓名:", 12, 0);
    LCD_ShowChinese(36, 1, WHITE, HEADER_COLOR, "周则均", 12, 0);

    LCD_ShowChinese(6, 15, CYAN, HEADER_COLOR, "学号:", 12, 0);
    LCD_ShowChinese(36, 15, WHITE, HEADER_COLOR, "202409502216", 12, 0);
}

/* 只显示这一次按下的键：擦掉上一次的字符，再画新的，屏幕上永远只有一个字符 */
static void UI_ShowKey(u8 pos)
{
    char ch = KEY_GetChar(pos);

    LCD_Fill(KEY_X, KEY_Y,
             KEY_X + 8 * KEY_ZOOM - 1, KEY_Y + 16 * KEY_ZOOM - 1, BLACK);

    LCD_ShowCharZoom(KEY_X, KEY_Y, UI_KeyColor(ch), BLACK, (u8)ch, KEY_ZOOM);
}

int main(void)
{
    u8 key;

    delay_init();                   /* SysTick 延时 */
    LCD_Init();                     /* TFT 初始化，竖屏 128x160 */
    KEY_Init();                     /* 矩阵键盘 GPIO 初始化 */

    LCD_Clear(BLACK);
    UI_ShowHeader();                /* 姓名学号固定显示，键值区域留空 */

    while(1)
    {
        key = KEY_Scan();
        if(key < KEY_NUM)
        {
            UI_ShowKey(key);
        }
    }
}
