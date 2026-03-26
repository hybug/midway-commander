# -*- coding: utf-8 -*-
"""
文本格式化工具 (Text Formatter)

提供各种文本格式化功能。
"""

from typing import List, Dict, Any


class TextFormatter:
    """文本格式化类"""
    
    @staticmethod
    def format_box(text: str, width: int = 60, title: str = "") -> str:
        """
        格式化带框文本
        
        Args:
            text: 文本内容
            width: 框宽度
            title: 标题
            
        Returns:
            格式化文本
        """
        lines = text.split('\n')
        
        result = []
        
        # 顶部边框
        if title:
            result.append('╔' + '═' * (width - 2) + '╗')
            result.append('║' + title.center(width - 2) + '║')
            result.append('╠' + '═' * (width - 2) + '╣')
        else:
            result.append('╔' + '═' * (width - 2) + '╗')
            
        # 内容
        for line in lines:
            # 截断或填充
            if len(line) > width - 4:
                line = line[:width-7] + '...'
            formatted = '║ ' + line.ljust(width - 4) + ' ║'
            result.append(formatted)
            
        # 底部边框
        result.append('╚' + '═' * (width - 2) + '╝')
        
        return '\n'.join(result)
        
    @staticmethod
    def format_table(headers: List[str], rows: List[List[str]], 
                    col_widths: List[int] = None) -> str:
        """
        格式化表格
        
        Args:
            headers: 表头
            rows: 行数据
            col_widths: 列宽
            
        Returns:
            格式化表格
        """
        if col_widths is None:
            # 自动计算列宽
            col_widths = []
            for i in range(len(headers)):
                max_width = len(headers[i])
                for row in rows:
                    if i < len(row):
                        max_width = max(max_width, len(row[i]))
                col_widths.append(max_width + 2)
                
        # 构建分隔线
        separator = '+' + '+'.join(['-' * w for w in col_widths]) + '+'
        
        result = [separator]
        
        # 表头
        header_row = '|' + '|'.join(
            headers[i].center(col_widths[i]) for i in range(len(headers))
        ) + '|'
        result.append(header_row)
        result.append(separator)
        
        # 数据行
        for row in rows:
            data_row = '|' + '|'.join(
                str(row[i] if i < len(row) else '').ljust(col_widths[i]) 
                for i in range(len(headers))
            ) + '|'
            result.append(data_row)
            
        result.append(separator)
        
        return '\n'.join(result)
        
    @staticmethod
    def format_list(items: List[str], numbered: bool = True) -> str:
        """
        格式化列表
        
        Args:
            items: 列表项
            numbered: 是否编号
            
        Returns:
            格式化列表
        """
        result = []
        for i, item in enumerate(items, 1):
            if numbered:
                result.append(f"{i}. {item}")
            else:
                result.append(f"  • {item}")
        return '\n'.join(result)
        
    @staticmethod
    def format_telegram(sender: str, recipient: str, 
                       content: str, timestamp: str) -> str:
        """
        格式化电报
        
        Args:
            sender: 发件人
            recipient: 收件人
            content: 内容
            timestamp: 时间戳
            
        Returns:
            格式化电报
        """
        lines = [
            "╔" + "═" * 58 + "╗",
            "║" + "【电 报】".center(56) + "║",
            "╠" + "═" * 58 + "╣",
            f"║ 发件人: {sender.ljust(49)} ║",
            f"║ 收件人: {recipient.ljust(49)} ║",
            f"║ 时间:   {timestamp.ljust(49)} ║",
            "╠" + "═" * 58 + "╣",
        ]
        
        # 内容
        content_lines = content.split('\n')
        for line in content_lines:
            if len(line) > 54:
                # 长行换行
                while line:
                    chunk = line[:54]
                    line = line[54:]
                    lines.append(f"║ {chunk.ljust(54)} ║")
            else:
                lines.append(f"║ {line.ljust(54)} ║")
                
        lines.append("╚" + "═" * 58 + "╝")
        
        return '\n'.join(lines)
        
    @staticmethod
    def highlight(text: str, keyword: str) -> str:
        """
        高亮关键词
        
        Args:
            text: 文本
            keyword: 关键词
            
        Returns:
            高亮后的文本
        """
        return text.replace(keyword, f"**{keyword}**")
