# Projects move to "past" after their "end" date (_projects/*.md), and open
# positions disappear after their "expires" date (_data/positions.yml).
require 'date'

Jekyll::Hooks.register :site, :post_read do |site|
  today = site.time.to_date

  site.collections['projects'].docs.each do |project|
    last_day = project.data['end']
    project.data['category'] = 'past' if last_day && Date.parse(last_day.to_s) < today
  end

  positions = site.data['positions'] || []
  site.data['positions'] = positions.reject { |position| Date.parse(position['expires'].to_s) < today }
end
