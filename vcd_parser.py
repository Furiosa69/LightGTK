from data_model import VCD_DATABASE, VCDSignal

def parse_vcd_file(filepath):
    """
    一个简化的 VCD 解析器，只关注时间戳和二值信号变化。
    
    注意：这是一个高度简化的版本，生产环境请使用 pyvcd 等专业库。
    """
    VCD_DATABASE.clear() # 清空旧数据
    current_time = 0
    id_to_signal = {}  # 存储 VCD ID 到 VCDSignal 对象的映射

    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            parts = line.split()

            if not parts:
                continue

            # 1. 解析头信息，建立 ID 到信号的映射
            if parts[0] == '$var':
                # 示例: $var wire 1 $s1 clk $end
                signal_type, width, id_code, name = parts[1:5]
                width = int(width)
                signal_obj = VCDSignal(name, id_code, width)
                VCD_DATABASE[name] = signal_obj
                id_to_signal[id_code] = signal_obj
            
            # 2. 解析时间戳
            elif parts[0].startswith('#'):
                current_time = parts[0][1:] # 移除 '#'
                
            # 3. 解析值变化
            # VCD 格式：<value><id> 或 <value> <id>
            elif parts[0] in ('0', '1'): # 简化为只处理单比特二值信号
                value = parts[0]
                id_code = parts[1]
                
                if id_code in id_to_signal:
                    id_to_signal[id_code].add_value(current_time, value)
            
            # 处理粘连的值变化，如 1$s1
            elif len(parts[0]) > 1 and parts[0][1:] in id_to_signal:
                value = parts[0][0]
                id_code = parts[0][1:]
                
                if id_code in id_to_signal:
                    id_to_signal[id_code].add_value(current_time, value)

    print(f"解析完成，找到 {len(VCD_DATABASE)} 个信号。")
