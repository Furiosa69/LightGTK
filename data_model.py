
class VCDSignal:
    """存储单个信号的波形数据"""
    def __init__(self, name, id_code, width):
        self.name = name          # 信号名，如 'clk'
        self.id_code = id_code    # VCD中的别名，如 '$s1'
        self.width = width        # 位宽
        self.times = []           # 时间点列表 (Time)
        self.values = []          # 对应时间点的值列表 (Value)

    def add_value(self, time, value):
        """添加一个时间-值对"""
        self.times.append(float(time))
        # 简化处理：将 '0', '1' 转换为数字 0, 1，其他值视为 0
        self.values.append(int(value) if value in ('0', '1') else 0)

# 全局存储所有信号
VCD_DATABASE = {}
