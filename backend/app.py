from app import create_app
from app.services.tcp_server import start_tcp_server
from app.services.predictive_control import PredictiveWindowController
import threading
import time
import logging

app = create_app()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def start_predictive_control_task(app):
    """启动预测控制定时任务"""
    controller = PredictiveWindowController()

    logger.info('预测控制定时任务已启动')
    logger.info('等待60秒后开始首次检查...')
    time.sleep(60)

    while True:
        try:
            with app.app_context():
                logger.info('========== 执行预测控制检查 ==========')

                # 获取配置状态
                config = controller.get_prediction_config()
                logger.info(f'预测自动开窗状态: {"已启用" if config["enabled"] else "未启用"}')
                logger.info(f'开窗角度: {config["angle"]}°')
                logger.info(f'预测时间范围: {config["hours"]}小时')

                thresholds = controller.get_thresholds()
                logger.info(f'阈值配置 - 温度: {thresholds["temp_min"]}~{thresholds["temp_max"]}°C')
                logger.info(f'阈值配置 - 湿度: {thresholds["humidity_min"]}~{thresholds["humidity_max"]}%')

                result = controller.check_prediction_and_control()

                # 处理返回的列表结果
                if isinstance(result, list):
                    for device_result in result:
                        status = device_result.get('status')
                        device_id = device_result.get('device_id', '未知')
                        if status == 'success':
                            logger.info(f'✅ 设备 {device_id}: 自动开窗成功')
                            logger.info(f'   原因: {device_result.get("reason")}')
                            logger.info(f'   角度: {device_result.get("angle")}°')
                        elif status == 'queued':
                            logger.info(f'⏳ 设备 {device_id}: 指令已排队(设备离线)')
                        elif status == 'no_action':
                            logger.info(f'ℹ️ 设备 {device_id}: 无需操作')
                            logger.info(f'   预测温湿度在正常范围内')
                        elif status == 'error':
                            logger.error(f'❌ 设备 {device_id}: 处理失败')
                            logger.error(f'   原因: {device_result.get("reason")}')
                else:
                    # 处理单个结果（如跳过等）
                    status = result.get('status')
                    reason = result.get('reason')
                    if status == 'skipped':
                        logger.info(f'⏭️ 预测控制跳过: {reason}')
                    elif status == 'executed':
                        logger.info(f'✅ 预测控制执行成功')

                logger.info('========================================')

        except Exception as e:
            logger.error(f'预测控制任务执行失败: {e}', exc_info=True)

        time.sleep(600)


if __name__ == '__main__':
    tcp_thread = threading.Thread(target=start_tcp_server, args=(app,))
    tcp_thread.daemon = True
    tcp_thread.start()

    prediction_thread = threading.Thread(target=start_predictive_control_task, args=(app,))
    prediction_thread.daemon = True
    prediction_thread.start()
    logger.info('预测控制定时任务已启动')

    app.run(host='0.0.0.0', port=5000, debug=False)