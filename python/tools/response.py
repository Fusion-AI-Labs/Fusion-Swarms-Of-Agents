from python.helpers.tool import Tool, Response


class ResponseTool(Tool):

    async def execute(self, **kwargs):
        return Response(message=self.args["text"] if "text" in self.args else self.args["message"], break_loop=True)

    async def before_execution(self, **kwargs):
        # self.log = self.agent.context.log.log(type="response", heading=f"{self.agent.agent_name}: Responding", content=self.args.get("text", ""))
        # don't log here anymore, we have the live_response extension now
        pass

    async def after_execution(self, response, **kwargs):
        # do not add anything to the history or output
        # Check both persistent (new) and temporary (legacy) for the log item
        log = None
        if self.loop_data:
            log = (
                self.loop_data.params_persistent.get("log_item_response")
                or self.loop_data.params_temporary.get("log_item_response")
            )
        if log:
            log.update(finished=True)  # mark the message as finished
